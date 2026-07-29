from __future__ import annotations

from argo.cognition.models import (
    CognitiveRequest,
    ExecutionPlan,
    IntentKind,
    PlanStep,
    UserIntent,
)


class DeterministicPlanner:
    """Safe baseline planner used until an LLM planner is introduced."""

    def create_plan(self, request: CognitiveRequest, intent: UserIntent) -> ExecutionPlan:
        if intent.kind is IntentKind.ANSWER:
            return ExecutionPlan(goal=intent.goal, steps=[])

        steps = [
            PlanStep(id="understand", description="Clarify goal, constraints and success criteria"),
            PlanStep(
                id="prepare",
                description="Gather required context and select capabilities",
                depends_on=("understand",),
            ),
            PlanStep(
                id="execute",
                description="Execute the selected approach",
                depends_on=("prepare",),
            ),
            PlanStep(
                id="verify",
                description="Verify the result against the success criteria",
                depends_on=("execute",),
            ),
        ]
        return ExecutionPlan(goal=request.message, steps=steps)
