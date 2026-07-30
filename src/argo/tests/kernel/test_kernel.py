from collections.abc import Mapping, Sequence
from typing import Any

from argo.kernel import (
    CognitiveKernel,
    ContextItem,
    DeterministicResponseAdapter,
    EventKind,
    KernelPlan,
    KernelRequest,
    KernelResponse,
    PlannedAction,
    ToolResult,
)


class Context:
    def retrieve(self, request: KernelRequest) -> Sequence[ContextItem]:
        return (ContextItem("test", f"context:{request.message}", 0.9),)


class Planner:
    def create_plan(
        self,
        request: KernelRequest,
        context: Sequence[ContextItem],
    ) -> KernelPlan:
        del context
        return KernelPlan(
            request.message,
            (
                PlannedAction(
                    "run",
                    "Run demo tool",
                    "demo",
                    {"value": 3},
                ),
            ),
        )


class Tools:
    def execute(self, name: str, arguments: Mapping[str, Any]) -> ToolResult:
        return ToolResult(name, True, output=arguments["value"] * 2)


class MemoryWriter:
    def __init__(self) -> None:
        self.responses: list[KernelResponse] = []

    def record(self, request: KernelRequest, response: KernelResponse) -> None:
        del request
        self.responses.append(response)


def test_kernel_runs_request_through_ports_and_emits_events() -> None:
    memory = MemoryWriter()
    kernel = CognitiveKernel(
        context=Context(),
        planner=Planner(),
        tools=Tools(),
        responses=DeterministicResponseAdapter(),
        memory_writer=memory,
    )
    events: list[str] = []
    kernel.events.subscribe_all(lambda event: events.append(event.kind))

    response = kernel.handle(KernelRequest("Organizza la demo"))

    assert response.answer == "Plan created for: Organizza la demo (1 actions, 1 completed)."
    assert response.tool_results[0].output == 6
    assert len(memory.responses) == 1
    assert EventKind.REQUEST_RECEIVED in events
    assert EventKind.TOOL_COMPLETED in events
    assert EventKind.RESPONSE_CREATED in events
    assert response.correlation_id is not None

    snapshot = kernel.metrics.snapshot()
    assert snapshot.counters["requests.total"] == 1
    assert snapshot.counters["requests.succeeded"] == 1
    assert len(snapshot.timings["request.duration"]) == 1
