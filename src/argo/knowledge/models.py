from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class KnowledgeSourceType(StrEnum):
    FILE = "file"
    TEXT = "text"
    WEB = "web"
    EMAIL = "email"
    NOTE = "note"
    REPOSITORY = "repository"
    OTHER = "other"


@dataclass(slots=True, frozen=True)
class KnowledgeItem:
    title: str
    source_type: KnowledgeSourceType
    content_hash: str
    source_uri: str | None = None
    file_type: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Knowledge item title cannot be empty.")
        if not self.content_hash.strip():
            raise ValueError("Knowledge item content hash cannot be empty.")


@dataclass(slots=True, frozen=True)
class KnowledgeChunk:
    knowledge_item_id: int
    chunk_index: int
    content: str
    page_number: int | None = None
    token_count: int = 0
    metadata: dict[str, object] = field(default_factory=dict)
    embedding: list[float] | None = None
    id: int | None = None
    created_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.knowledge_item_id < 1:
            raise ValueError("knowledge_item_id must be greater than zero.")
        if self.chunk_index < 0:
            raise ValueError("chunk_index cannot be negative.")
        if not self.content.strip():
            raise ValueError("Knowledge chunk content cannot be empty.")
        if self.page_number is not None and self.page_number < 1:
            raise ValueError("page_number must be greater than zero.")
        if self.token_count < 0:
            raise ValueError("token_count cannot be negative.")
