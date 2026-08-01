from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class GoalStatus(StrEnum):
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class AgentStep:
    id: str
    description: str
    tool_name: str | None = None
    arguments: dict[str, Any] = field(default_factory=dict)
    sensitive: bool = False


@dataclass(frozen=True, slots=True)
class AgentPlan:
    goal: str
    steps: tuple[AgentStep, ...]


@dataclass(frozen=True, slots=True)
class AgentRun:
    id: int
    goal: str
    status: GoalStatus
    plan_json: str
    result_json: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime
