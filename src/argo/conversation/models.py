from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any

from argo.ai.models import ChatRole


def _empty_metadata() -> Mapping[str, Any]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class Conversation:
    """Persistent ARGO conversation."""

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    archived: bool = False

    def __post_init__(self) -> None:
        if self.id <= 0:
            raise ValueError("Conversation id must be positive.")

        if not self.title.strip():
            raise ValueError("Conversation title cannot be empty.")

        if self.updated_at < self.created_at:
            raise ValueError("Conversation updated_at cannot precede created_at.")


@dataclass(frozen=True, slots=True)
class ConversationMessage:
    """Persistent message belonging to a conversation."""

    id: int
    conversation_id: int
    role: ChatRole
    content: str
    created_at: datetime
    token_count: int | None = None
    metadata: Mapping[str, Any] = field(default_factory=_empty_metadata)

    def __post_init__(self) -> None:
        if self.id <= 0:
            raise ValueError("Message id must be positive.")

        if self.conversation_id <= 0:
            raise ValueError("Message conversation id must be positive.")

        if not self.content.strip():
            raise ValueError("Message content cannot be empty.")

        if self.token_count is not None and self.token_count < 0:
            raise ValueError("Message token count cannot be negative.")

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(dict(self.metadata)),
        )
