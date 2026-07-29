import pytest

from argo.cognition.models import ExecutionPlan, IntentKind, PlanStep, UserIntent


def test_intent_rejects_empty_goal() -> None:
    with pytest.raises(ValueError, match="goal"):
        UserIntent(IntentKind.ANSWER, "")


def test_plan_rejects_duplicate_step_ids() -> None:
    with pytest.raises(ValueError, match="unique"):
        ExecutionPlan(
            goal="test",
            steps=[
                PlanStep(id="same", description="one"),
                PlanStep(id="same", description="two"),
            ],
        )


def test_plan_rejects_unknown_dependency() -> None:
    with pytest.raises(ValueError, match="unknown dependencies"):
        ExecutionPlan(
            goal="test",
            steps=[PlanStep(id="execute", description="execute", depends_on=("missing",))],
        )
