from __future__ import annotations

from typing import Any

from argo.cognition.contracts import ToolRegistry
from argo.cognition.models import ExecutionPlan, StepStatus, ToolCall


class PlanExecutionError(RuntimeError):
    pass


class PlanExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    def execute(self, plan: ExecutionPlan) -> dict[str, Any]:
        results: dict[str, Any] = {}
        completed_calls: list[tuple[ToolCall, Any]] = []

        for step in plan.steps:
            unmet = [dependency for dependency in step.depends_on if dependency not in results]
            if unmet:
                step.status = StepStatus.SKIPPED
                step.error = f"unmet dependencies: {', '.join(unmet)}"
                continue

            step.status = StepStatus.RUNNING
            if step.tool_call is None:
                step.result = {"status": "completed"}
                results[step.id] = step.result
                step.status = StepStatus.COMPLETED
                continue

            try:
                result = self._registry.execute(step.tool_call)
                completed_calls.append((step.tool_call, result))
                step.result = result
                results[step.id] = result
                step.status = StepStatus.COMPLETED
            except Exception as exc:
                step.status = StepStatus.FAILED
                step.error = str(exc)
                self._rollback(completed_calls)
                raise PlanExecutionError(f"step {step.id!r} failed") from exc

        return results

    def _rollback(self, completed_calls: list[tuple[ToolCall, Any]]) -> None:
        for call, result in reversed(completed_calls):
            try:
                self._registry.rollback(call, result)
            except Exception:
                # Rollback is best-effort; the original failure remains authoritative.
                continue
