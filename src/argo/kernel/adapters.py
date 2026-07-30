from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from argo.kernel.ports import (
    ContextItem,
    KernelPlan,
    KernelRequest,
    KernelResponse,
    PlannedAction,
    ToolResult,
)


class EmptyContextAdapter:
    def retrieve(self, request: KernelRequest) -> Sequence[ContextItem]:
        del request
        return ()


class NoOpPlannerAdapter:
    def create_plan(
        self,
        request: KernelRequest,
        context: Sequence[ContextItem],
    ) -> KernelPlan | None:
        del request, context
        return None


class NullToolAdapter:
    def execute(self, name: str, arguments: Mapping[str, Any]) -> ToolResult:
        del arguments
        return ToolResult(
            tool_name=name,
            success=False,
            error=f"Tool not configured: {name}",
        )


class DeterministicResponseAdapter:
    def generate(
        self,
        request: KernelRequest,
        context: Sequence[ContextItem],
        plan: KernelPlan | None,
        tool_results: Sequence[ToolResult],
    ) -> str:
        del context
        successful = sum(result.success for result in tool_results)
        if plan is None:
            return request.message
        return (
            f"Plan created for: {plan.goal} ({len(plan.actions)} actions, {successful} completed)."
        )


class NullMemoryWriteAdapter:
    def record(self, request: KernelRequest, response: KernelResponse) -> None:
        del request, response


class SimplePlannerAdapter:
    """Small deterministic planner useful until an LLM planner is connected."""

    def create_plan(
        self,
        request: KernelRequest,
        context: Sequence[ContextItem],
    ) -> KernelPlan | None:
        del context
        lowered = request.message.casefold()
        planning_markers = ("organizza", "pianifica", "crea un piano", "plan")
        if not any(marker in lowered for marker in planning_markers):
            return None
        return KernelPlan(
            goal=request.message,
            actions=(
                PlannedAction("understand", "Clarify goal and constraints"),
                PlannedAction("prepare", "Collect context and choose capabilities"),
                PlannedAction("execute", "Execute the selected approach"),
                PlannedAction("verify", "Verify the result"),
            ),
        )
