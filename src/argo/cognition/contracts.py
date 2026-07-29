from __future__ import annotations

from typing import Any, Protocol

from argo.cognition.models import (
    CognitiveRequest,
    ContextItem,
    ExecutionPlan,
    ToolCall,
    UserIntent,
)


class IntentClassifier(Protocol):
    def classify(self, request: CognitiveRequest) -> UserIntent: ...


class Planner(Protocol):
    def create_plan(self, request: CognitiveRequest, intent: UserIntent) -> ExecutionPlan: ...


class ContextProvider(Protocol):
    def retrieve(self, request: CognitiveRequest, intent: UserIntent) -> list[ContextItem]: ...


class AnswerGenerator(Protocol):
    def generate(
        self,
        request: CognitiveRequest,
        intent: UserIntent,
        context: list[ContextItem],
        plan: ExecutionPlan | None,
        tool_results: dict[str, Any],
    ) -> str: ...


class Tool(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def execute(self, arguments: dict[str, Any]) -> Any: ...

    def rollback(self, result: Any) -> None: ...


class ToolRegistry(Protocol):
    def has(self, name: str) -> bool: ...

    def execute(self, call: ToolCall) -> Any: ...

    def rollback(self, call: ToolCall, result: Any) -> None: ...
