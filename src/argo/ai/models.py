from dataclasses import dataclass, field
from enum import StrEnum


class ChatRole(StrEnum):
    """Supported roles in an AI conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """A message exchanged with an AI provider."""

    role: ChatRole
    content: str

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError(
                "Chat message content cannot be empty."
            )

    def to_provider_dict(self) -> dict[str, str]:
        """Return the provider-neutral message representation."""

        return {
            "role": self.role.value,
            "content": self.content,
        }


@dataclass(frozen=True, slots=True)
class ChatRequest:
    """Provider-neutral request for a chat completion."""

    messages: tuple[ChatMessage, ...]
    temperature: float | None = None

    def __post_init__(self) -> None:
        if not self.messages:
            raise ValueError(
                "Chat request must contain at least one message."
            )

        if (
            self.temperature is not None
            and self.temperature < 0
        ):
            raise ValueError(
                "Chat request temperature cannot be negative."
            )

    @classmethod
    def from_messages(
        cls,
        messages: list[ChatMessage],
        temperature: float | None = None,
    ) -> "ChatRequest":
        """Create a request from a mutable message collection."""

        return cls(
            messages=tuple(messages),
            temperature=temperature,
        )


@dataclass(frozen=True, slots=True)
class ChatResponse:
    """Provider-neutral response returned by an AI provider."""

    message: ChatMessage
    model: str
    done: bool = True
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_duration_ns: int | None = None
    metadata: dict[str, object] = field(
        default_factory=dict
    )