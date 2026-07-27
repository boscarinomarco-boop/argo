from pathlib import Path

from argo.memory.database import Database
from argo.memory.models import Memory, MemoryCategory
from argo.memory.normalizer import MemoryNormalizer


class SemanticMemoryRepository:
    """Persistence layer for semantic memories."""

    def __init__(
        self,
        database: Database,
        normalizer: MemoryNormalizer | None = None,
    ) -> None:
        self.database = database
        self.normalizer = normalizer or MemoryNormalizer()

    @classmethod
    def from_default_path(cls) -> "SemanticMemoryRepository":
        """Create a repository using ARGO's default database path."""

        database = Database(Path("data/argo.db"))
        database.initialize()

        return cls(database)

    def upsert(
        self,
        memory: Memory,
        source_conversation_id: int | None = None,
    ) -> int:
        """
        Insert or update a semantic memory.

        Equivalent memories are identified by category and normalized value.
        """

        normalized_memory = self.normalizer.normalize(memory)

        if not normalized_memory.value:
            raise ValueError("Memory value cannot be empty.")

        normalized_value = self.normalizer.normalize_for_comparison(normalized_memory.value)

        with self.database.connection() as connection:
            row = connection.execute(
                """
                INSERT INTO memories (
                    category,
                    value,
                    normalized_value,
                    source,
                    confidence,
                    source_conversation_id
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(category, normalized_value)
                DO UPDATE SET
                    value = excluded.value,
                    source = excluded.source,
                    confidence = MAX(
                        memories.confidence,
                        excluded.confidence
                    ),
                    source_conversation_id = COALESCE(
                        excluded.source_conversation_id,
                        memories.source_conversation_id
                    ),
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
                """,
                (
                    normalized_memory.category.value,
                    normalized_memory.value,
                    normalized_value,
                    normalized_memory.source,
                    normalized_memory.confidence,
                    source_conversation_id,
                ),
            ).fetchone()

        if row is None:
            raise RuntimeError("Unable to persist memory.")

        return int(row["id"])

    def upsert_many(
        self,
        memories: list[Memory],
        source_conversation_id: int | None = None,
    ) -> list[int]:
        """Insert or update multiple semantic memories."""

        normalized_memories = self.normalizer.normalize_many(memories)

        return [
            self.upsert(
                memory=memory,
                source_conversation_id=source_conversation_id,
            )
            for memory in normalized_memories
        ]

    def add_memory(
        self,
        memory: Memory,
        source_conversation_id: int | None = None,
    ) -> int:
        """Backward-compatible alias for upsert()."""

        return self.upsert(
            memory=memory,
            source_conversation_id=source_conversation_id,
        )

    def add_memories(
        self,
        memories: list[Memory],
        source_conversation_id: int | None = None,
    ) -> list[int]:
        """Backward-compatible alias for upsert_many()."""

        return self.upsert_many(
            memories=memories,
            source_conversation_id=source_conversation_id,
        )

    def list_memories(self) -> list[dict[str, object]]:
        """Return semantic memories with persistence metadata."""

        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    category,
                    value,
                    normalized_value,
                    source,
                    confidence,
                    source_conversation_id,
                    created_at,
                    updated_at
                FROM memories
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()

        return [
            {
                "id": int(row["id"]),
                "category": str(row["category"]),
                "value": str(row["value"]),
                "normalized_value": str(row["normalized_value"]),
                "source": str(row["source"]),
                "confidence": float(row["confidence"]),
                "source_conversation_id": row["source_conversation_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]

    def get_memories(self) -> list[Memory]:
        """Return semantic memories as domain models."""

        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    category,
                    value,
                    source,
                    confidence
                FROM memories
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()

        memories: list[Memory] = []

        for row in rows:
            try:
                category = MemoryCategory(str(row["category"]))
            except ValueError:
                category = MemoryCategory.GENERAL

            memories.append(
                Memory(
                    category=category,
                    value=str(row["value"]),
                    source=str(row["source"]),
                    confidence=float(row["confidence"]),
                )
            )

        return memories

    def delete_memory(self, memory_id: int) -> None:
        """Delete a semantic memory by database identifier."""

        with self.database.connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM memories
                WHERE id = ?
                """,
                (memory_id,),
            )

        if cursor.rowcount == 0:
            raise ValueError(f"Memory {memory_id} not found.")
