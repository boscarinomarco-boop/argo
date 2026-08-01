from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import pytest

from argo.agent.models import GoalStatus
from argo.agent.repository import AgentRunRepository
from argo.agent.service import AgentPlanningError, AgentService, ApprovalRequiredError
from argo.agent.tools import AgentTool, AgentToolRegistry
from argo.ai.models import ChatMessage, ChatResponse, ChatRole


@dataclass
class FakeProvider:
    content: str

    def chat(self, request):
        del request
        return ChatResponse(
            message=ChatMessage(role=ChatRole.ASSISTANT, content=self.content),
            model="fake",
        )


def build_service(content: str) -> AgentService:
    connection = sqlite3.connect(":memory:")
    tools = AgentToolRegistry()
    tools.register(AgentTool("echo", "Echo input", lambda args: args["value"]))
    return AgentService(
        provider=FakeProvider(content),
        repository=AgentRunRepository(connection),
        tools=tools,
    )


def test_plan_and_execute_tool() -> None:
    service = build_service(
        '{"steps":[{"id":"one","description":"Echo",'
        '"tool_name":"echo","arguments":{"value":"ok"}}]}'
    )
    plan = service.plan("Do it")
    result = service.execute(plan)
    assert result.status is GoalStatus.COMPLETED
    assert result.outputs == {"one": "ok"}
    assert service.history()[0].status is GoalStatus.COMPLETED


def test_sensitive_step_requires_approval() -> None:
    service = build_service(
        '{"steps":[{"id":"one","description":"Sensitive",'
        '"tool_name":"echo","arguments":{"value":"ok"},"sensitive":true}]}'
    )
    plan = service.plan("Do it")
    with pytest.raises(ApprovalRequiredError):
        service.execute(plan)
    assert service.history()[0].status is GoalStatus.FAILED


def test_invalid_planner_response() -> None:
    service = build_service("not json")
    with pytest.raises(AgentPlanningError):
        service.plan("Do it")
