import json
import sqlite3
from datetime import datetime

from argo.knowledge.ingestion import KnowledgeChunkDraft
from argo.knowledge.models import KnowledgeChunk, KnowledgeItem, KnowledgeSourceType
from argo.memory.database import Database


class KnowledgeRepository:
    """Persistence layer for ARGO's knowledge base."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def create_item(self, item: KnowledgeItem) -> int:
        with self.database.connection() as connection:
            try:
                row = connection.execute(
                    """
                    INSERT INTO knowledge_items (
                        title,
                        source_type,
                        source_uri,
                        file_type,
                        content_hash,
                        metadata_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    RETURNING id
                    """,
                    (
                        item.title.strip(),
                        item.source_type.value,
                        item.source_uri,
                        item.file_type,
                        item.content_hash.strip(),
                        self._serialize_metadata(item.metadata),
                    ),
                ).fetchone()
            except sqlite3.IntegrityError as error:
                raise ValueError(
                    f"Knowledge item with hash {item.content_hash!r} already exists."
                ) from error

        if row is None:
            raise RuntimeError("Unable to persist knowledge item.")

        return int(row["id"])

    def create_item_with_chunks(
        self,
        item: KnowledgeItem,
        chunks: list[KnowledgeChunkDraft],
    ) -> int:
        """Persist one knowledge item and all chunks atomically."""
        if not chunks:
            raise ValueError("A knowledge item must contain at least one chunk.")

        expected_indexes = list(range(len(chunks)))
        actual_indexes = [chunk.chunk_index for chunk in chunks]
        if actual_indexes != expected_indexes:
            raise ValueError("Chunk indexes must be contiguous and start at zero.")

        with self.database.connection() as connection:
            try:
                row = connection.execute(
                    """
                    INSERT INTO knowledge_items (
                        title, source_type, source_uri, file_type,
                        content_hash, metadata_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    RETURNING id
                    """,
                    (
                        item.title.strip(),
                        item.source_type.value,
                        item.source_uri,
                        item.file_type,
                        item.content_hash.strip(),
                        self._serialize_metadata(item.metadata),
                    ),
                ).fetchone()
                if row is None:
                    raise RuntimeError("Unable to persist knowledge item.")

                item_id = int(row["id"])
                for chunk in chunks:
                    connection.execute(
                        """
                        INSERT INTO knowledge_chunks (
                            knowledge_item_id, chunk_index, content,
                            page_number, token_count, metadata_json, embedding
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item_id,
                            chunk.chunk_index,
                            chunk.content.strip(),
                            chunk.page_number,
                            chunk.token_count,
                            self._serialize_metadata(chunk.metadata),
                            self._serialize_embedding(chunk.embedding),
                        ),
                    )
            except sqlite3.IntegrityError as error:
                raise ValueError(
                    f"Knowledge item with hash {item.content_hash!r} already exists."
                ) from error

        return item_id

    def get_item(self, item_id: int) -> KnowledgeItem:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    title,
                    source_type,
                    source_uri,
                    file_type,
                    content_hash,
                    metadata_json,
                    created_at,
                    updated_at
                FROM knowledge_items
                WHERE id = ?
                """,
                (item_id,),
            ).fetchone()

        if row is None:
            raise ValueError(f"Knowledge item {item_id} not found.")

        return self._item_from_row(row)

    def get_item_by_hash(self, content_hash: str) -> KnowledgeItem | None:
        with self.database.connection() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    title,
                    source_type,
                    source_uri,
                    file_type,
                    content_hash,
                    metadata_json,
                    created_at,
                    updated_at
                FROM knowledge_items
                WHERE content_hash = ?
                """,
                (content_hash.strip(),),
            ).fetchone()

        return None if row is None else self._item_from_row(row)

    def list_items(self) -> list[KnowledgeItem]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    title,
                    source_type,
                    source_uri,
                    file_type,
                    content_hash,
                    metadata_json,
                    created_at,
                    updated_at
                FROM knowledge_items
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()

        return [self._item_from_row(row) for row in rows]

    def update_item(self, item_id: int, item: KnowledgeItem) -> None:
        with self.database.connection() as connection:
            try:
                cursor = connection.execute(
                    """
                    UPDATE knowledge_items
                    SET
                        title = ?,
                        source_type = ?,
                        source_uri = ?,
                        file_type = ?,
                        content_hash = ?,
                        metadata_json = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        item.title.strip(),
                        item.source_type.value,
                        item.source_uri,
                        item.file_type,
                        item.content_hash.strip(),
                        self._serialize_metadata(item.metadata),
                        item_id,
                    ),
                )
            except sqlite3.IntegrityError as error:
                raise ValueError(
                    f"Knowledge item with hash {item.content_hash!r} already exists."
                ) from error

        if cursor.rowcount == 0:
            raise ValueError(f"Knowledge item {item_id} not found.")

    def delete_item(self, item_id: int) -> None:
        with self.database.connection() as connection:
            cursor = connection.execute(
                "DELETE FROM knowledge_items WHERE id = ?",
                (item_id,),
            )

        if cursor.rowcount == 0:
            raise ValueError(f"Knowledge item {item_id} not found.")

    def replace_chunks(
        self,
        item_id: int,
        chunks: list[KnowledgeChunk],
    ) -> list[int]:
        if any(chunk.knowledge_item_id != item_id for chunk in chunks):
            raise ValueError("Every chunk must reference the supplied knowledge item.")

        with self.database.connection() as connection:
            exists = connection.execute(
                "SELECT 1 FROM knowledge_items WHERE id = ?",
                (item_id,),
            ).fetchone()
            if exists is None:
                raise ValueError(f"Knowledge item {item_id} not found.")

            connection.execute(
                "DELETE FROM knowledge_chunks WHERE knowledge_item_id = ?",
                (item_id,),
            )

            chunk_ids: list[int] = []
            for chunk in chunks:
                row = connection.execute(
                    """
                    INSERT INTO knowledge_chunks (
                        knowledge_item_id,
                        chunk_index,
                        content,
                        page_number,
                        token_count,
                        metadata_json,
                        embedding
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    RETURNING id
                    """,
                    (
                        chunk.knowledge_item_id,
                        chunk.chunk_index,
                        chunk.content.strip(),
                        chunk.page_number,
                        chunk.token_count,
                        self._serialize_metadata(chunk.metadata),
                        self._serialize_embedding(chunk.embedding),
                    ),
                ).fetchone()
                if row is None:
                    raise RuntimeError("Unable to persist knowledge chunk.")
                chunk_ids.append(int(row["id"]))

        return chunk_ids

    def get_chunks(self, item_id: int) -> list[KnowledgeChunk]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
               SELECT
                    id,
                    knowledge_item_id,
                    chunk_index,
                    content,
                    page_number,
                    token_count,
                    metadata_json,
                    embedding,
                    created_at
                FROM knowledge_chunks
                WHERE knowledge_item_id = ?
                ORDER BY chunk_index ASC
                """,
                (item_id,),
            ).fetchall()

        return [self._chunk_from_row(row) for row in rows]

    def search_chunks(
        self,
        query: str,
        *,
        limit: int = 10,
    ) -> list[KnowledgeChunk]:
        """
        Full-text search over stored knowledge chunks.
        """

        sql = """
            SELECT
                id,
                knowledge_item_id,
                chunk_index,
                content,
                page_number,
                token_count,
                metadata_json,
                embedding,
                created_at
            FROM knowledge_chunks
            WHERE content LIKE ?
            ORDER BY knowledge_item_id, chunk_index
            LIMIT ?
        """

        with self.database.connection() as connection:
            rows = connection.execute(
                sql,
                (f"%{query}%", limit),
            ).fetchall()

        return [self._chunk_from_row(row) for row in rows]

    @staticmethod
    def _serialize_metadata(metadata: dict[str, object]) -> str:
        try:
            return json.dumps(metadata, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError) as error:
            raise ValueError("Knowledge metadata must be JSON serializable.") from error

    @staticmethod
    def _deserialize_metadata(raw_metadata: str) -> dict[str, object]:
        value = json.loads(raw_metadata)
        if not isinstance(value, dict):
            raise ValueError("Stored knowledge metadata is not a JSON object.")
        return value

    @classmethod
    def _item_from_row(cls, row: sqlite3.Row) -> KnowledgeItem:
        return KnowledgeItem(
            id=int(row["id"]),
            title=str(row["title"]),
            source_type=KnowledgeSourceType(str(row["source_type"])),
            source_uri=row["source_uri"],
            file_type=row["file_type"],
            content_hash=str(row["content_hash"]),
            metadata=cls._deserialize_metadata(str(row["metadata_json"])),
            created_at=datetime.fromisoformat(str(row["created_at"])),
            updated_at=datetime.fromisoformat(str(row["updated_at"])),
        )

    @classmethod
    def _chunk_from_row(cls, row: sqlite3.Row) -> KnowledgeChunk:
        return KnowledgeChunk(
            id=int(row["id"]),
            knowledge_item_id=int(row["knowledge_item_id"]),
            chunk_index=int(row["chunk_index"]),
            content=str(row["content"]),
            page_number=row["page_number"],
            token_count=int(row["token_count"]),
            metadata=cls._deserialize_metadata(str(row["metadata_json"])),
            created_at=datetime.fromisoformat(str(row["created_at"])),
            embedding=cls._deserialize_embedding(row["embedding"]),
        )

    @staticmethod
    def _serialize_embedding(
        embedding: list[float] | None,
    ) -> str | None:
        if embedding is None:
            return None

        return json.dumps(embedding)

    @staticmethod
    def _deserialize_embedding(
        value: str | None,
    ) -> list[float] | None:
        if value is None:
            return None

        return json.loads(value)
