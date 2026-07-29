from __future__ import annotations

from typing import Any

from argo.cognition.models import CognitiveRequest, ContextItem, ExecutionPlan, UserIntent


class DeterministicAnswerGenerator:
    """Testable fallback. Production adapters can delegate to the existing AI provider."""

    def generate(
        self,
        request: CognitiveRequest,
        intent: UserIntent,
        context: list[ContextItem],
        plan: ExecutionPlan | None,
        tool_results: dict[str, Any],
    ) -> str:
        del request, context
        if tool_results:
            completed = ", ".join(sorted(tool_results))
            return f"Completed: {completed}."
        if plan is not None and plan.steps:
            return f"Plan created for: {intent.goal} ({len(plan.steps)} steps)."
        return f"Understood: {intent.goal}"
