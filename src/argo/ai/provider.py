from collections.abc import Iterator
from typing import Protocol, runtime_checkable

from argo.ai.models import ChatRequest, ChatResponse


class AIProviderError(RuntimeError):
    """Raised when an AI provider cannot complete a request."""


@runtime_checkable
class AIProvider(Protocol):
    """Provider-neutral interface for AI chat completion."""

    def chat(self, request: ChatRequest) -> ChatResponse:
        """Generate an assistant response."""

        ...


@runtime_checkable
class StreamingAIProvider(AIProvider, Protocol):
    """AI provider that can yield assistant text incrementally."""

    def stream_chat(self, request: ChatRequest) -> Iterator[str]:
        """Yield assistant text chunks as soon as they are available."""

        ...


__all__ = [
    "AIProvider",
    "AIProviderError",
    "StreamingAIProvider",
]
