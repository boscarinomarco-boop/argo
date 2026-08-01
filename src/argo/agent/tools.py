from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


class UnknownAgentToolError(LookupError):
    pass


@dataclass(frozen=True, slots=True)
class AgentTool:
    name: str
    description: str
    handler: Callable[[dict[str, Any]], Any]
    sensitive: bool = False


class AgentToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, AgentTool] = {}

    def register(self, tool: AgentTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> AgentTool:
        try:
            return self._tools[name]
        except KeyError:
            raise UnknownAgentToolError(name) from None

    def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        return self.get(name).handler(arguments)

    def descriptions(self) -> tuple[dict[str, object], ...]:
        return tuple(
            {
                "name": tool.name,
                "description": tool.description,
                "sensitive": tool.sensitive,
            }
            for tool in sorted(self._tools.values(), key=lambda item: item.name)
        )
