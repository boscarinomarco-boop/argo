from abc import ABC, abstractmethod
from collections.abc import Sequence

from ollama import Client, ResponseError

Message = dict[str, str]


class AIProviderError(RuntimeError):
    """Raised when an AI provider cannot complete a request."""


class AIProvider(ABC):
    """Common interface implemented by every AI model provider."""

    @abstractmethod
    def chat(self, messages: Sequence[Message]) -> str:
        """Generate a response from a sequence of chat messages."""


class OllamaProvider(AIProvider):
    """AI provider backed by a local Ollama server."""

    def __init__(
        self,
        model: str,
        host: str = "http://localhost:11434",
    ) -> None:
        self.model = model
        self.client = Client(host=host)

    def chat(self, messages: Sequence[Message]) -> str:
        try:
            response = self.client.chat(
                model=self.model,
                messages=list(messages),
            )
        except (ConnectionError, ResponseError) as exc:
            raise AIProviderError(f"Unable to communicate with Ollama: {exc}") from exc

        content = response.message.content

        if not content:
            raise AIProviderError("Ollama returned an empty response.")

        return content
