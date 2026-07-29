from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class IntentKind(StrEnum):
    ANSWER = "answer"
    PLAN = "plan"
    ACT = "act"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class UserIntent:
    kind: IntentKind
    goal: str
    requires_tools: bool = False
    confidence: float = 1.0

    def __post_init__(self) -> None:
        if not self.goal.strip():
            raise ValueError("goal cannot be empty")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class ToolCall:
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.tool_name.strip():
            raise ValueError("tool_name cannot be empty")


@dataclass(slots=True)
class PlanStep:
    id: str
    description: str
    tool_call: ToolCall | None = None
    depends_on: tuple[str, ...] = ()
    status: StepStatus = StepStatus.PENDING
    result: Any | None = None
    error: str | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValueError("step id cannot be empty")
        if not self.description.strip():
            raise ValueError("step description cannot be empty")
        if self.id in self.depends_on:
            raise ValueError("a step cannot depend on itself")


@dataclass(slots=True)
class ExecutionPlan:
    goal: str
    steps: list[PlanStep]
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.goal.strip():
            raise ValueError("plan goal cannot be empty")
        ids = [step.id for step in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("step ids must be unique")
        known = set(ids)
        for step in self.steps:
            unknown = set(step.depends_on) - known
            if unknown:
                raise ValueError(f"unknown dependencies for {step.id}: {sorted(unknown)}")


@dataclass(frozen=True, slots=True)
class ContextItem:
    source: str
    content: str
    score: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CognitiveRequest:
    message: str
    conversation_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("message cannot be empty")


@dataclass(frozen=True, slots=True)
class CognitiveResponse:
    answer: str
    intent: UserIntent
    plan: ExecutionPlan | None
    context: tuple[ContextItem, ...] = ()
    tool_results: dict[str, Any] = field(default_factory=dict)
