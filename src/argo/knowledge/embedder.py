from abc import ABC, abstractmethod
from typing import Any

from ollama import Client, ResponseError


class Embedder(ABC):
    """Provider-neutral interface for text embeddings."""

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Generate an embedding vector for the supplied text."""
        raise NotImplementedError


class OllamaEmbedder(Embedder):
    """Generate embeddings through Ollama's local HTTP API."""

    def __init__(
        self,
        provider: Any | None = None,
        model: str = "nomic-embed-text",
        host: str | None = None,
    ) -> None:
        # `provider` is retained for compatibility with the current
        # KnowledgeService construction, but embeddings use Ollama's
        # official Client API directly.
        self.provider = provider
        self.model = model
        self.client = Client(host=host) if host else Client()

    def embed(self, text: str) -> list[float]:
        normalized_text = text.strip()
        if not normalized_text:
            raise ValueError("Text to embed cannot be empty.")

        try:
            response = self.client.embed(
                model=self.model,
                input=normalized_text,
            )
        except ResponseError as error:
            raise RuntimeError(
                f"Ollama could not generate an embedding with model "
                f"{self.model!r}: {error}"
            ) from error

        embeddings = response.get("embeddings")
        if not embeddings:
            raise RuntimeError("Ollama returned no embeddings.")

        vector = embeddings[0]
        if not vector:
            raise RuntimeError("Ollama returned an empty embedding vector.")

        return [float(value) for value in vector]


__all__ = [
    "Embedder",
    "OllamaEmbedder",
]
