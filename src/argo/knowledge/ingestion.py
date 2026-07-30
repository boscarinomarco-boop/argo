from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter


@dataclass(slots=True, frozen=True)
class KnowledgeChunkDraft:
    chunk_index: int
    content: str
    page_number: int | None = None
    token_count: int = 0
    metadata: dict[str, object] = field(default_factory=dict)
    embedding: list[float] | None = None

    def __post_init__(self) -> None:
        if self.chunk_index < 0:
            raise ValueError("chunk_index cannot be negative.")
        if not self.content.strip():
            raise ValueError("Chunk draft content cannot be empty.")
        if self.page_number is not None and self.page_number < 1:
            raise ValueError("page_number must be greater than zero.")
        if self.token_count < 0:
            raise ValueError("token_count cannot be negative.")


@dataclass(slots=True, frozen=True)
class KnowledgeImportResult:
    item_id: int
    title: str
    source_uri: str
    file_type: str
    section_count: int
    chunk_count: int
    character_count: int
    content_hash: str
    duplicate: bool
    elapsed_seconds: float


@dataclass(slots=True, frozen=True)
class KnowledgeImportFailure:
    path: Path
    error: str


@dataclass(slots=True, frozen=True)
class KnowledgeBatchResult:
    imported: tuple[KnowledgeImportResult, ...]
    failures: tuple[KnowledgeImportFailure, ...]
    skipped_files: int
    elapsed_seconds: float

    @property
    def imported_count(self) -> int:
        return sum(not result.duplicate for result in self.imported)

    @property
    def duplicate_count(self) -> int:
        return sum(result.duplicate for result in self.imported)


class IngestionTimer:
    def __init__(self) -> None:
        self._started_at = perf_counter()

    def elapsed(self) -> float:
        return perf_counter() - self._started_at


__all__ = [
    "IngestionTimer",
    "KnowledgeBatchResult",
    "KnowledgeChunkDraft",
    "KnowledgeImportFailure",
    "KnowledgeImportResult",
]
