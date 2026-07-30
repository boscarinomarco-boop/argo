from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any
from uuid import uuid4


class EventKind(StrEnum):
    KERNEL_STARTED = "kernel.started"
    KERNEL_STOPPED = "kernel.stopped"
    REQUEST_RECEIVED = "request.received"
    CONTEXT_RETRIEVED = "context.retrieved"
    PLAN_CREATED = "plan.created"
    TOOL_STARTED = "tool.started"
    TOOL_COMPLETED = "tool.completed"
    TOOL_FAILED = "tool.failed"
    RESPONSE_CREATED = "response.created"
    MEMORY_WRITTEN = "memory.written"
    ERROR = "kernel.error"


@dataclass(frozen=True, slots=True)
class KernelEvent:
    kind: str
    payload: Mapping[str, Any] = field(default_factory=dict)
    correlation_id: str | None = None
    source: str = "kernel"
    event_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        object.__setattr__(self, "payload", MappingProxyType(dict(self.payload)))


@dataclass(frozen=True, slots=True)
class EventDeliveryFailure:
    event: KernelEvent
    handler_name: str
    error: Exception
