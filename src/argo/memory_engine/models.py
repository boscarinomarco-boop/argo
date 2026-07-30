from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class MemoryKind(StrEnum):
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
    PROFILE = "profile"
    WORKING = "working"
    REFLECTION = "reflection"


@dataclass(frozen=True, slots=True)
class MemoryRecord:
    kind: MemoryKind
    content: str
    importance: float = 0.5
    confidence: float = 1.0
    source: str = "manual"
    conversation_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("memory content cannot be empty")
        if not 0.0 <= self.importance <= 1.0:
            raise ValueError("importance must be between 0 and 1")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class MemoryQuery:
    text: str = ""
    kinds: tuple[MemoryKind, ...] = ()
    conversation_id: str | None = None
    limit: int = 10
    minimum_score: float = 0.0

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("limit must be positive")
        if not 0.0 <= self.minimum_score <= 1.0:
            raise ValueError("minimum_score must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class RankedMemory:
    memory: MemoryRecord
    score: float


@dataclass(frozen=True, slots=True)
class ConsolidationReport:
    inspected: int
    created: int
    skipped: int
