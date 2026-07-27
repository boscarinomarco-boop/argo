from pathlib import Path

from argo.memory.database import Database


class MemoryRepository:
    """Persistence layer for conversations and messages."""

    def __init__(self, database: Database) -> None:
        self.database = database

    @classmethod
    def from_default_path(cls) -> "MemoryRepository":
        database = Database(Path("data/argo.db"))
        database.initialize()
        return cls(database)

    def create_conversation(self, title: str | None = None) -> int:
        with self.database.connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO conversations(title)
                VALUES (?)
                """,
                (title,),
            )

            conversation_id = cursor.lastrowid

        if conversation_id is None:
            raise RuntimeError("Unable to create conversation.")

        return int(conversation_id)

    def conversation_exists(self, conversation_id: int) -> bool:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        return row is not None

    def get_conversation_title(
        self,
        conversation_id: int,
    ) -> str | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT title
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()

        if row is None:
            raise ValueError(f"Conversation {conversation_id} not found.")

        return row["title"]

    def update_conversation_title(
        self,
        conversation_id: int,
        title: str,
    ) -> None:
        with self.database.connection() as connection:
            cursor = connection.execute(
                """
                UPDATE conversations
                SET title = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (title, conversation_id),
            )

        if cursor.rowcount == 0:
            raise ValueError(f"Conversation {conversation_id} not found.")

    def list_conversations(self) -> list[dict[str, object]]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    conversations.id,
                    conversations.title,
                    conversations.created_at,
                    conversations.updated_at,
                    COUNT(messages.id) AS message_count
                FROM conversations
                LEFT JOIN messages
                    ON messages.conversation_id = conversations.id
                GROUP BY conversations.id
                ORDER BY conversations.updated_at DESC,
                         conversations.id DESC
                """
            ).fetchall()

        return [
            {
                "id": int(row["id"]),
                "title": row["title"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "message_count": int(row["message_count"]),
            }
            for row in rows
        ]

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
    ) -> None:
        with self.database.connection() as connection:
            connection.execute(
                """
                INSERT INTO messages(
                    conversation_id,
                    role,
                    content
                )
                VALUES (?, ?, ?)
                """,
                (
                    conversation_id,
                    role,
                    content,
                ),
            )

            connection.execute(
                """
                UPDATE conversations
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (conversation_id,),
            )

    def get_messages(
        self,
        conversation_id: int,
    ) -> list[dict[str, str]]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id
                """,
                (conversation_id,),
            ).fetchall()

        return [
            {
                "role": row["role"],
                "content": row["content"],
            }
            for row in rows
        ]
