from __future__ import annotations

from argo.cognition.contracts import (
    AnswerGenerator,
    ContextProvider,
    IntentClassifier,
    Planner,
    ToolRegistry,
)
from argo.cognition.executor import PlanExecutor
from argo.cognition.models import CognitiveRequest, CognitiveResponse, IntentKind


class CognitiveRuntime:
    def __init__(
        self,
        classifier: IntentClassifier,
        planner: Planner,
        context_provider: ContextProvider,
        generator: AnswerGenerator,
        tool_registry: ToolRegistry,
    ) -> None:
        self._classifier = classifier
        self._planner = planner
        self._context_provider = context_provider
        self._generator = generator
        self._executor = PlanExecutor(tool_registry)

    def handle(self, request: CognitiveRequest) -> CognitiveResponse:
        intent = self._classifier.classify(request)
        context = self._context_provider.retrieve(request, intent)
        plan = None
        tool_results: dict[str, object] = {}

        if intent.kind is not IntentKind.ANSWER:
            plan = self._planner.create_plan(request, intent)
            if any(step.tool_call is not None for step in plan.steps):
                tool_results = self._executor.execute(plan)

        answer = self._generator.generate(request, intent, context, plan, tool_results)
        return CognitiveResponse(
            answer=answer,
            intent=intent,
            plan=plan,
            context=tuple(context),
            tool_results=tool_results,
        )
