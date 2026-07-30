from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class KernelRequest:
    message: str
    conversation_id: str | None = None
    user_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class ContextItem:
    source: str
    content: str
    score: float = 1.0
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class PlannedAction:
    action_id: str
    description: str
    tool_name: str | None = None
    arguments: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "arguments", MappingProxyType(dict(self.arguments)))


@dataclass(frozen=True, slots=True)
class KernelPlan:
    goal: str
    actions: tuple[PlannedAction, ...] = ()


@dataclass(frozen=True, slots=True)
class ToolResult:
    tool_name: str
    success: bool
    output: Any = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class KernelResponse:
    answer: str
    plan: KernelPlan | None = None
    context: tuple[ContextItem, ...] = ()
    tool_results: tuple[ToolResult, ...] = ()
    correlation_id: str | None = None


class ContextPort(Protocol):
    def retrieve(self, request: KernelRequest) -> Sequence[ContextItem]: ...


class PlannerPort(Protocol):
    def create_plan(
        self,
        request: KernelRequest,
        context: Sequence[ContextItem],
    ) -> KernelPlan | None: ...


class ToolPort(Protocol):
    def execute(self, name: str, arguments: Mapping[str, Any]) -> ToolResult: ...


class ResponsePort(Protocol):
    def generate(
        self,
        request: KernelRequest,
        context: Sequence[ContextItem],
        plan: KernelPlan | None,
        tool_results: Sequence[ToolResult],
    ) -> str: ...


class MemoryWritePort(Protocol):
    def record(
        self,
        request: KernelRequest,
        response: KernelResponse,
    ) -> None: ...


class KernelComponent(Protocol):
    def start(self) -> None: ...

    def stop(self) -> None: ...
