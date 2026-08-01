from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from argo.agent.models import AgentPlan, AgentStep, GoalStatus
from argo.agent.repository import AgentRunRepository
from argo.agent.tools import AgentToolRegistry
from argo.ai.models import ChatMessage, ChatRequest, ChatRole
from argo.ai.provider import AIProvider


class AgentPlanningError(RuntimeError):
    pass


class ApprovalRequiredError(RuntimeError):
    def __init__(self, step: AgentStep) -> None:
        super().__init__(f"Approval required for step {step.id}: {step.description}")
        self.step = step


@dataclass(frozen=True, slots=True)
class AgentExecutionResult:
    run_id: int
    status: GoalStatus
    outputs: dict[str, Any]


class AgentService:
    def __init__(
        self,
        *,
        provider: AIProvider,
        repository: AgentRunRepository,
        tools: AgentToolRegistry,
    ) -> None:
        self._provider = provider
        self._repository = repository
        self._tools = tools

    def plan(self, goal: str, *, max_steps: int = 6) -> AgentPlan:
        if not goal.strip():
            raise ValueError("Goal cannot be empty.")
        tool_manifest = json.dumps(self._tools.descriptions(), ensure_ascii=False)
        request = ChatRequest(
            messages=(
                ChatMessage(
                    role=ChatRole.SYSTEM,
                    content=(
                        "Sei il planner di ARGO. Restituisci esclusivamente JSON valido con "
                        'questa forma: {"steps":[{"id":"step-1",'
                        '"description":"...","tool_name":null,'
                        '"arguments":{},"sensitive":false}]}. '
                        f"Usa al massimo {max_steps} step. Usa solo i tool dichiarati. "
                        "Uno step senza tool rappresenta ragionamento o verifica. "
                        f"Tool disponibili: {tool_manifest}"
                    ),
                ),
                ChatMessage(role=ChatRole.USER, content=goal),
            ),
            temperature=0,
        )
        raw = self._provider.chat(request).message.content
        payload = _extract_json(raw)
        steps_data = payload.get("steps")
        if not isinstance(steps_data, list) or not steps_data:
            raise AgentPlanningError("The planner returned no executable steps.")
        steps: list[AgentStep] = []
        for index, item in enumerate(steps_data[:max_steps], start=1):
            if not isinstance(item, dict):
                raise AgentPlanningError("Invalid step returned by planner.")
            tool_name = item.get("tool_name")
            if tool_name is not None:
                tool_name = str(tool_name)
                self._tools.get(tool_name)
            raw_arguments = item.get("arguments")
            arguments: dict[str, Any] = (
                {str(key): value for key, value in raw_arguments.items()}
                if isinstance(raw_arguments, dict)
                else {}
            )
            steps.append(
                AgentStep(
                    id=str(item.get("id") or f"step-{index}"),
                    description=str(item.get("description") or "Execute step"),
                    tool_name=tool_name,
                    arguments=arguments,
                    sensitive=bool(item.get("sensitive", False)),
                )
            )
        return AgentPlan(goal=goal, steps=tuple(steps))

    def execute(self, plan: AgentPlan, *, approved: bool = False) -> AgentExecutionResult:
        run = self._repository.create(plan)
        self._repository.update(run.id, status=GoalStatus.RUNNING)
        outputs: dict[str, Any] = {}
        try:
            for step in plan.steps:
                if step.sensitive and not approved:
                    raise ApprovalRequiredError(step)
                if step.tool_name is None:
                    outputs[step.id] = {"status": "completed", "description": step.description}
                else:
                    outputs[step.id] = self._tools.execute(step.tool_name, step.arguments)
            self._repository.update(run.id, status=GoalStatus.COMPLETED, result=outputs)
            return AgentExecutionResult(run.id, GoalStatus.COMPLETED, outputs)
        except Exception as error:
            self._repository.update(
                run.id,
                status=GoalStatus.FAILED,
                result=outputs,
                error=str(error),
            )
            raise

    def history(self, *, limit: int = 20):
        return self._repository.list(limit=limit)


def _extract_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1]).strip()
        if text.startswith("json"):
            text = text[4:].strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise AgentPlanningError("Planner response did not contain JSON.")
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError as error:
        raise AgentPlanningError(f"Invalid planner JSON: {error}") from error
    if not isinstance(payload, dict):
        raise AgentPlanningError("Planner response must be a JSON object.")
    return payload
