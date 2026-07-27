import json
import sqlite3
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from argo.ai.models import ChatRole
from argo.conversation.models import (
    Conversation,
    ConversationMessage,
)


class ConversationNotFoundError(LookupError):
    """Raised when a requested conversation does not exist."""


class ConversationRepository:
    """SQLite repository for conversations and messages."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def create_conversation(
        self,
        title: str = "Nuova conversazione",
    ) -> Conversation:
        normalized_title = self._normalize_title(title)
        timestamp = self._serialize_datetime(self._now())

        cursor = self._connection.execute(
            """
            INSERT INTO conversations (
                title,
                created_at,
                updated_at,
                archived
            )
            VALUES (?, ?, ?, 0)
            """,
            (
                normalized_title,
                timestamp,
                timestamp,
            ),
        )
        self._connection.commit()

        conversation_id = cursor.lastrowid

        if conversation_id is None:
            raise RuntimeError("SQLite did not return a conversation id.")

        return self.get_conversation(conversation_id)

    def get_conversation(
        self,
        conversation_id: int,
    ) -> Conversation:
        row = self._connection.execute(
            """
            SELECT
                id,
                title,
                created_at,
                updated_at,
                archived
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            raise ConversationNotFoundError(f"Conversation {conversation_id} does not exist.")

        return self._conversation_from_row(row)

    def list_conversations(
        self,
        *,
        include_archived: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Conversation]:
        self._validate_pagination(
            limit=limit,
            offset=offset,
        )

        conditions: list[str] = []
        parameters: list[object] = []

        if not include_archived:
            conditions.append("archived = 0")

        query = """
            SELECT
                id,
                title,
                created_at,
                updated_at,
                archived
            FROM conversations
        """

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY updated_at DESC, id DESC"

        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            parameters.extend([limit, offset])
        elif offset:
            query += " LIMIT -1 OFFSET ?"
            parameters.append(offset)

        rows = self._connection.execute(
            query,
            parameters,
        ).fetchall()

        return [self._conversation_from_row(row) for row in rows]

    def rename_conversation(
        self,
        conversation_id: int,
        title: str,
    ) -> Conversation:
        normalized_title = self._normalize_title(title)
        timestamp = self._serialize_datetime(self._now())

        cursor = self._connection.execute(
            """
            UPDATE conversations
            SET
                title = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                normalized_title,
                timestamp,
                conversation_id,
            ),
        )

        if cursor.rowcount == 0:
            self._connection.rollback()
            raise ConversationNotFoundError(f"Conversation {conversation_id} does not exist.")

        self._connection.commit()

        return self.get_conversation(conversation_id)

    def archive_conversation(
        self,
        conversation_id: int,
    ) -> Conversation:
        return self._set_archived(
            conversation_id=conversation_id,
            archived=True,
        )

    def restore_conversation(
        self,
        conversation_id: int,
    ) -> Conversation:
        return self._set_archived(
            conversation_id=conversation_id,
            archived=False,
        )

    def delete_conversation(
        self,
        conversation_id: int,
    ) -> bool:
        cursor = self._connection.execute(
            """
            DELETE FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        )
        self._connection.commit()

        return cursor.rowcount > 0

    def add_message(
        self,
        conversation_id: int,
        role: ChatRole,
        content: str,
        *,
        token_count: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> ConversationMessage:
        normalized_content = content.strip()

        if not normalized_content:
            raise ValueError("Message content cannot be empty.")

        if role == ChatRole.SYSTEM:
            raise ValueError("Persistent conversation messages cannot use the system role.")

        if token_count is not None and token_count < 0:
            raise ValueError("Message token count cannot be negative.")

        self._ensure_conversation_exists(conversation_id)

        normalized_metadata = dict(metadata or {})
        metadata_json = self._serialize_metadata(normalized_metadata)
        timestamp = self._serialize_datetime(self._now())

        cursor = self._connection.execute(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                created_at,
                token_count,
                metadata_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                conversation_id,
                role.value,
                normalized_content,
                timestamp,
                token_count,
                metadata_json,
            ),
        )

        self._connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
            """,
            (
                timestamp,
                conversation_id,
            ),
        )

        self._connection.commit()

        message_id = cursor.lastrowid

        if message_id is None:
            raise RuntimeError("SQLite did not return a message id.")

        return self.get_message(message_id)

    def get_message(
        self,
        message_id: int,
    ) -> ConversationMessage:
        row = self._connection.execute(
            """
            SELECT
                id,
                conversation_id,
                role,
                content,
                created_at,
                token_count,
                metadata_json
            FROM messages
            WHERE id = ?
            """,
            (message_id,),
        ).fetchone()

        if row is None:
            raise LookupError(f"Message {message_id} does not exist.")

        return self._message_from_row(row)

    def messages(
        self,
        conversation_id: int,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[ConversationMessage]:
        self._validate_pagination(
            limit=limit,
            offset=offset,
        )
        self._ensure_conversation_exists(conversation_id)

        query = """
            SELECT
                id,
                conversation_id,
                role,
                content,
                created_at,
                token_count,
                metadata_json
            FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, id ASC
        """
        parameters: list[object] = [conversation_id]

        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            parameters.extend([limit, offset])
        elif offset:
            query += " LIMIT -1 OFFSET ?"
            parameters.append(offset)

        rows = self._connection.execute(
            query,
            parameters,
        ).fetchall()

        return [self._message_from_row(row) for row in rows]

    def count_messages(
        self,
        conversation_id: int,
    ) -> int:
        self._ensure_conversation_exists(conversation_id)

        row = self._connection.execute(
            """
            SELECT COUNT(*) AS message_count
            FROM messages
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            return 0

        return int(row["message_count"])

    def clear_messages(
        self,
        conversation_id: int,
    ) -> int:
        self._ensure_conversation_exists(conversation_id)

        cursor = self._connection.execute(
            """
            DELETE FROM messages
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        )

        self._connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
            """,
            (
                self._serialize_datetime(self._now()),
                conversation_id,
            ),
        )

        self._connection.commit()

        return cursor.rowcount

    def _set_archived(
        self,
        conversation_id: int,
        *,
        archived: bool,
    ) -> Conversation:
        timestamp = self._serialize_datetime(self._now())

        cursor = self._connection.execute(
            """
            UPDATE conversations
            SET
                archived = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                int(archived),
                timestamp,
                conversation_id,
            ),
        )

        if cursor.rowcount == 0:
            self._connection.rollback()
            raise ConversationNotFoundError(f"Conversation {conversation_id} does not exist.")

        self._connection.commit()

        return self.get_conversation(conversation_id)

    def _ensure_conversation_exists(
        self,
        conversation_id: int,
    ) -> None:
        row = self._connection.execute(
            """
            SELECT 1
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            raise ConversationNotFoundError(f"Conversation {conversation_id} does not exist.")

    def _create_schema(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                archived INTEGER NOT NULL DEFAULT 0
                    CHECK (archived IN (0, 1))
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL
                    CHECK (role IN ('user', 'assistant', 'tool')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                token_count INTEGER
                    CHECK (
                        token_count IS NULL
                        OR token_count >= 0
                    ),
                metadata_json TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS
                idx_conversations_updated_at
            ON conversations(updated_at DESC);

            CREATE INDEX IF NOT EXISTS
                idx_messages_conversation_id
            ON messages(conversation_id, created_at, id);
            """
        )
        self._connection.commit()

    @staticmethod
    def _conversation_from_row(
        row: sqlite3.Row,
    ) -> Conversation:
        return Conversation(
            id=int(row["id"]),
            title=str(row["title"]),
            created_at=ConversationRepository._parse_datetime(str(row["created_at"])),
            updated_at=ConversationRepository._parse_datetime(str(row["updated_at"])),
            archived=bool(row["archived"]),
        )

    @staticmethod
    def _message_from_row(
        row: sqlite3.Row,
    ) -> ConversationMessage:
        return ConversationMessage(
            id=int(row["id"]),
            conversation_id=int(row["conversation_id"]),
            role=ChatRole(str(row["role"])),
            content=str(row["content"]),
            created_at=ConversationRepository._parse_datetime(str(row["created_at"])),
            token_count=(int(row["token_count"]) if row["token_count"] is not None else None),
            metadata=ConversationRepository._parse_metadata(str(row["metadata_json"])),
        )

    @staticmethod
    def _normalize_title(title: str) -> str:
        normalized_title = title.strip()

        if not normalized_title:
            raise ValueError("Conversation title cannot be empty.")

        return normalized_title

    @staticmethod
    def _serialize_metadata(
        metadata: Mapping[str, Any],
    ) -> str:
        try:
            return json.dumps(
                metadata,
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            )
        except (TypeError, ValueError) as error:
            raise ValueError("Message metadata must be JSON serializable.") from error

    @staticmethod
    def _parse_metadata(
        metadata_json: str,
    ) -> dict[str, Any]:
        try:
            value = json.loads(metadata_json)
        except json.JSONDecodeError as error:
            raise ValueError("Stored message metadata is not valid JSON.") from error

        if not isinstance(value, dict):
            raise ValueError("Stored message metadata must be a JSON object.")

        return value

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC)

    @staticmethod
    def _serialize_datetime(value: datetime) -> str:
        if value.tzinfo is None:
            raise ValueError("Datetime values must include timezone information.")

        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _parse_datetime(value: str) -> datetime:
        parsed = datetime.fromisoformat(value)

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)

        return parsed.astimezone(UTC)

    @staticmethod
    def _validate_pagination(
        *,
        limit: int | None,
        offset: int,
    ) -> None:
        if limit is not None and limit < 0:
            raise ValueError("Limit cannot be negative.")

        if offset < 0:
            raise ValueError("Offset cannot be negative.")

    def add_messages(
        self,
        conversation_id: int,
        messages: Sequence[
            tuple[
                ChatRole,
                str,
                int | None,
                Mapping[str, Any] | None,
            ]
        ],
    ) -> list[ConversationMessage]:
        """
        Persist multiple messages atomically.

        Each tuple contains:
        role, content, token_count, metadata.
        """

        if not messages:
            return []

        self._ensure_conversation_exists(conversation_id)

        prepared_messages: list[tuple[ChatRole, str, int | None, str]] = []

        for role, content, token_count, metadata in messages:
            normalized_content = content.strip()

            if not normalized_content:
                raise ValueError("Message content cannot be empty.")

            if role == ChatRole.SYSTEM:
                raise ValueError("Persistent conversation messages cannot use the system role.")

            if token_count is not None and token_count < 0:
                raise ValueError("Message token count cannot be negative.")

            prepared_messages.append(
                (
                    role,
                    normalized_content,
                    token_count,
                    self._serialize_metadata(metadata or {}),
                )
            )

        timestamp = self._serialize_datetime(self._now())
        message_ids: list[int] = []

        try:
            for (
                role,
                content,
                token_count,
                metadata_json,
            ) in prepared_messages:
                cursor = self._connection.execute(
                    """
                    INSERT INTO messages (
                        conversation_id,
                        role,
                        content,
                        created_at,
                        token_count,
                        metadata_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        conversation_id,
                        role.value,
                        content,
                        timestamp,
                        token_count,
                        metadata_json,
                    ),
                )

                message_id = cursor.lastrowid

                if message_id is None:
                    raise RuntimeError("SQLite did not return a message id.")

                message_ids.append(message_id)

            self._connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
                """,
                (
                    timestamp,
                    conversation_id,
                ),
            )

            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise

        return [self.get_message(message_id) for message_id in message_ids]
