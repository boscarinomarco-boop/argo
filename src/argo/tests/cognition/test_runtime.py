from argo.cognition import (
    CognitiveRequest,
    CognitiveRuntime,
    DeterministicAnswerGenerator,
    DeterministicPlanner,
    EmptyContextProvider,
    InMemoryToolRegistry,
    IntentKind,
    RuleBasedIntentClassifier,
)


def build_runtime() -> CognitiveRuntime:
    return CognitiveRuntime(
        classifier=RuleBasedIntentClassifier(),
        planner=DeterministicPlanner(),
        context_provider=EmptyContextProvider(),
        generator=DeterministicAnswerGenerator(),
        tool_registry=InMemoryToolRegistry(),
    )


def test_runtime_answers_without_plan() -> None:
    response = build_runtime().handle(CognitiveRequest("Cos'è ARGO?"))
    assert response.intent.kind is IntentKind.ANSWER
    assert response.plan is None
    assert response.answer.startswith("Understood:")


def test_runtime_creates_plan_for_planning_request() -> None:
    response = build_runtime().handle(CognitiveRequest("Organizza il festival"))
    assert response.intent.kind is IntentKind.PLAN
    assert response.plan is not None
    assert len(response.plan.steps) == 4
    assert response.answer.startswith("Plan created")
