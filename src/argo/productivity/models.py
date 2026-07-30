from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from enum import StrEnum


class TaskPriority(StrEnum):
    """Priority assigned to a local task."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


@dataclass(frozen=True, slots=True)
class Task:
    id: int
    title: str
    due_date: date | None
    priority: TaskPriority
    completed: bool
    created_at: datetime
    completed_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class Note:
    id: int
    title: str
    content: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class AgendaItem:
    id: int
    title: str
    event_date: date
    start_time: time | None
    end_time: time | None
    details: str | None
    created_at: datetime
