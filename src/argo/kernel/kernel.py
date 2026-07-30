from __future__ import annotations

from collections.abc import Sequence
from uuid import uuid4

from argo.kernel.bus import EventBus
from argo.kernel.events import EventKind, KernelEvent
from argo.kernel.lifecycle import KernelState, LifecycleManager
from argo.kernel.metrics import KernelMetrics
from argo.kernel.ports import (
    ContextItem,
    ContextPort,
    KernelPlan,
    KernelRequest,
    KernelResponse,
    MemoryWritePort,
    PlannerPort,
    ResponsePort,
    ToolPort,
    ToolResult,
)


class CognitiveKernel:
    def __init__(
        self,
        *,
        context: ContextPort,
        planner: PlannerPort,
        tools: ToolPort,
        responses: ResponsePort,
        memory_writer: MemoryWritePort,
        events: EventBus | None = None,
        metrics: KernelMetrics | None = None,
        lifecycle: LifecycleManager | None = None,
    ) -> None:
        self._context = context
        self._planner = planner
        self._tools = tools
        self._responses = responses
        self._memory_writer = memory_writer
        self.events = events or EventBus()
        self.metrics = metrics or KernelMetrics()
        self.lifecycle = lifecycle or LifecycleManager()

    def start(self) -> None:
        self.lifecycle.start()
        self.events.publish(KernelEvent(EventKind.KERNEL_STARTED))

    def stop(self) -> None:
        self.lifecycle.stop()
        self.events.publish(KernelEvent(EventKind.KERNEL_STOPPED))

    def handle(self, request: KernelRequest) -> KernelResponse:
        if self.lifecycle.state is not KernelState.RUNNING:
            self.start()

        correlation_id = str(uuid4())
        self.metrics.increment("requests.total")
        self.events.publish(
            KernelEvent(
                EventKind.REQUEST_RECEIVED,
                {"message": request.message},
                correlation_id=correlation_id,
            )
        )

        try:
            with self.metrics.timer("request.duration"):
                context = tuple(self._context.retrieve(request))
                self._emit_context(context, correlation_id)

                plan = self._planner.create_plan(request, context)
                if plan is not None:
                    self.events.publish(
                        KernelEvent(
                            EventKind.PLAN_CREATED,
                            {"goal": plan.goal, "actions": len(plan.actions)},
                            correlation_id=correlation_id,
                        )
                    )

                tool_results = self._execute_plan(plan, correlation_id)
                answer = self._responses.generate(
                    request,
                    context,
                    plan,
                    tool_results,
                )
                response = KernelResponse(
                    answer=answer,
                    plan=plan,
                    context=context,
                    tool_results=tool_results,
                    correlation_id=correlation_id,
                )
                self._memory_writer.record(request, response)
                self.events.publish(
                    KernelEvent(
                        EventKind.RESPONSE_CREATED,
                        {"answer_length": len(answer)},
                        correlation_id=correlation_id,
                    )
                )
                self.metrics.increment("requests.succeeded")
                return response
        except Exception as error:
            self.metrics.increment("requests.failed")
            self.events.publish(
                KernelEvent(
                    EventKind.ERROR,
                    {"error": str(error), "type": error.__class__.__name__},
                    correlation_id=correlation_id,
                )
            )
            raise

    def _execute_plan(
        self,
        plan: KernelPlan | None,
        correlation_id: str,
    ) -> tuple[ToolResult, ...]:
        if plan is None:
            return ()

        results: list[ToolResult] = []
        for action in plan.actions:
            if action.tool_name is None:
                continue
            self.events.publish(
                KernelEvent(
                    EventKind.TOOL_STARTED,
                    {"tool": action.tool_name, "action_id": action.action_id},
                    correlation_id=correlation_id,
                )
            )
            result = self._tools.execute(action.tool_name, action.arguments)
            results.append(result)
            event_kind = EventKind.TOOL_COMPLETED if result.success else EventKind.TOOL_FAILED
            self.events.publish(
                KernelEvent(
                    event_kind,
                    {"tool": action.tool_name, "action_id": action.action_id},
                    correlation_id=correlation_id,
                )
            )
        return tuple(results)

    def _emit_context(
        self,
        context: Sequence[ContextItem],
        correlation_id: str,
    ) -> None:
        self.events.publish(
            KernelEvent(
                EventKind.CONTEXT_RETRIEVED,
                {"items": len(context)},
                correlation_id=correlation_id,
            )
        )
