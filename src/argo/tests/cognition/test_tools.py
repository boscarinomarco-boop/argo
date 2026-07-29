from typing import Any

import pytest

from argo.cognition.executor import PlanExecutionError, PlanExecutor
from argo.cognition.models import ExecutionPlan, PlanStep, ToolCall
from argo.cognition.tools import InMemoryToolRegistry, UnknownToolError


class RecordingTool:
    name = "record"
    description = "Records a value"

    def __init__(self) -> None:
        self.values: list[str] = []

    def execute(self, arguments: dict[str, Any]) -> str:
        value = str(arguments["value"])
        self.values.append(value)
        return value

    def rollback(self, result: Any) -> None:
        self.values.remove(str(result))


class FailingTool:
    name = "fail"
    description = "Always fails"

    def execute(self, arguments: dict[str, Any]) -> None:
        del arguments
        raise RuntimeError("boom")

    def rollback(self, result: Any) -> None:
        del result


def test_registry_rejects_unknown_tool() -> None:
    registry = InMemoryToolRegistry()
    with pytest.raises(UnknownToolError):
        registry.execute(ToolCall("missing"))


def test_executor_rolls_back_completed_tools() -> None:
    recorder = RecordingTool()
    registry = InMemoryToolRegistry([recorder, FailingTool()])
    executor = PlanExecutor(registry)
    plan = ExecutionPlan(
        goal="atomic execution",
        steps=[
            PlanStep(
                id="record",
                description="record",
                tool_call=ToolCall("record", {"value": "created"}),
            ),
            PlanStep(
                id="fail",
                description="fail",
                tool_call=ToolCall("fail"),
                depends_on=("record",),
            ),
        ],
    )

    with pytest.raises(PlanExecutionError):
        executor.execute(plan)

    assert recorder.values == []
