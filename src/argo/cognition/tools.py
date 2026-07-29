from __future__ import annotations

from typing import Any

from argo.cognition.contracts import Tool
from argo.cognition.models import ToolCall


class UnknownToolError(LookupError):
    pass


class ToolExecutionError(RuntimeError):
    def __init__(self, tool_name: str, cause: Exception) -> None:
        super().__init__(f"tool {tool_name!r} failed: {cause}")
        self.tool_name = tool_name
        self.cause = cause


class InMemoryToolRegistry:
    def __init__(self, tools: list[Tool] | None = None) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def has(self, name: str) -> bool:
        return name in self._tools

    def execute(self, call: ToolCall) -> Any:
        tool = self._tools.get(call.tool_name)
        if tool is None:
            raise UnknownToolError(call.tool_name)
        try:
            return tool.execute(call.arguments)
        except Exception as exc:
            raise ToolExecutionError(call.tool_name, exc) from exc

    def rollback(self, call: ToolCall, result: Any) -> None:
        tool = self._tools.get(call.tool_name)
        if tool is None:
            raise UnknownToolError(call.tool_name)
        tool.rollback(result)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))
