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


__all__ = [
    "AIProvider",
    "AIProviderError",
]
