from collections.abc import Sequence
from typing import Protocol

from argo.memory.models import Memory


class MemoryExtractor(Protocol):
    """Extract semantic memories from text."""

    def extract(self, text: str) -> list[Memory]:
        """Return semantic memories extracted from text."""

        ...


class MemoryRepository(Protocol):
    """Persistence operations required by MemoryService."""

    def upsert_many(
        self,
        memories: list[Memory],
        source_conversation_id: int | None = None,
    ) -> list[int]:
        """Insert or update multiple semantic memories."""

        ...

    def get_memories(self) -> list[Memory]:
        """Return all semantic memories as domain models."""

        ...

    def list_memories(self) -> list[dict[str, object]]:
        """Return all semantic memories with persistence metadata."""

        ...

    def delete_memory(self, memory_id: int) -> None:
        """Delete a semantic memory by identifier."""

        ...


class MemoryService:
    """Coordinate semantic memory extraction and persistence."""

    def __init__(
        self,
        engine: MemoryExtractor,
        repository: MemoryRepository,
    ) -> None:
        self.engine = engine
        self.repository = repository

    def extract(self, text: str) -> list[Memory]:
        """Extract candidate memories without persisting them."""

        if not text.strip():
            return []

        return self.engine.extract(text)

    def learn(
        self,
        text: str,
        source_conversation_id: int | None = None,
    ) -> list[Memory]:
        """
        Extract and persist semantic memories from text.

        The returned collection contains the memories extracted by the engine.
        """

        if not text.strip():
            return []

        memories = self.engine.extract(text)

        if not memories:
            return []

        self.repository.upsert_many(
            memories=memories,
            source_conversation_id=source_conversation_id,
        )

        return memories

    def store(
        self,
        memories: Sequence[Memory],
        source_conversation_id: int | None = None,
    ) -> list[int]:
        """Persist semantic memories supplied by another application service."""

        memory_list = list(memories)

        if not memory_list:
            return []

        return self.repository.upsert_many(
            memories=memory_list,
            source_conversation_id=source_conversation_id,
        )

    def all(self) -> list[Memory]:
        """Return all persisted semantic memories as domain models."""

        return self.repository.get_memories()

    def records(self) -> list[dict[str, object]]:
        """Return semantic memories with persistence metadata."""

        return self.repository.list_memories()

    def forget(self, memory_id: int) -> None:
        """Delete a persisted semantic memory."""

        self.repository.delete_memory(memory_id)
