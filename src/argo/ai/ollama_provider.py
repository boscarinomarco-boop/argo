from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Protocol, cast

from ollama import Client

from argo.ai.models import ChatMessage, ChatRequest, ChatResponse, ChatRole
from argo.ai.provider import AIProviderError


class OllamaClient(Protocol):
    """Operations required from the Ollama Python client."""

    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        stream: bool,
        options: dict[str, object] | None = None,
        keep_alive: str | int | None = None,
    ) -> object:
        """Generate a chat completion."""

        ...

    def generate(
        self,
        *,
        model: str,
        prompt: str,
        stream: bool,
        keep_alive: str | int | None = None,
    ) -> object:
        """Generate text or preload a model."""

        ...


class OllamaStatusClient(Protocol):
    """Status operation exposed by the concrete Ollama client."""

    def list(self) -> object:
        """Return the locally installed Ollama models."""

        ...


class OllamaProvider:
    """AI provider backed by a local or remote Ollama server."""

    def __init__(
        self,
        model: str,
        host: str | None = None,
        client: OllamaClient | None = None,
        keep_alive: str | int | None = "30m",
    ) -> None:
        normalized_model = model.strip()

        if not normalized_model:
            raise ValueError("Ollama model cannot be empty.")

        self.model = normalized_model
        self.keep_alive = keep_alive
        self._last_stream_metadata: dict[str, object] = {}
        self._warmup_metadata: dict[str, object] = {}

        if client is not None:
            self.client = client
        elif host is not None:
            self.client = cast(OllamaClient, Client(host=host))
        else:
            self.client = cast(OllamaClient, Client())

    @property
    def last_stream_metadata(self) -> dict[str, object]:
        """Return timing/token metadata from the most recent stream."""

        return dict(self._last_stream_metadata)

    @property
    def warmup_metadata(self) -> dict[str, object]:
        """Return metadata from the most recent model warm-up."""

        return dict(self._warmup_metadata)

    def warm_up(self) -> dict[str, object]:
        """Preload the configured model and keep it resident in Ollama."""

        try:
            response = self.client.generate(
                model=self.model,
                prompt="",
                stream=False,
                keep_alive=self.keep_alive,
            )
        except Exception as error:
            raise AIProviderError(f"Ollama warm-up failed: {error}") from error

        metadata = self._build_metadata(response)
        total_duration = self._read_optional_int(response, "total_duration")
        if total_duration is not None:
            metadata["total_duration"] = total_duration
        self._warmup_metadata = metadata
        return dict(metadata)

    def status(self) -> tuple[bool, str]:
        """Check whether Ollama is reachable and the configured model exists."""

        try:
            status_client = cast(OllamaStatusClient, self.client)
            response = status_client.list()
        except Exception as error:
            return False, f"Ollama non raggiungibile: {error}"

        models = self._read_value(response, "models", default=())
        if not isinstance(models, (list, tuple)):
            return False, "Ollama ha restituito un elenco modelli non valido."

        installed = {
            str(
                self._read_value(
                    item,
                    "model",
                    default=self._read_value(item, "name", default=""),
                )
            )
            for item in models
        }
        if self.model not in installed:
            return False, (
                f"Il modello '{self.model}' non è installato. Esegui: ollama pull {self.model}"
            )

        return True, f"Ollama disponibile — modello: {self.model}"

    def chat(self, request: ChatRequest) -> ChatResponse:
        """Generate a non-streaming chat response through Ollama."""

        messages = [message.to_provider_dict() for message in request.messages]

        options: dict[str, object] | None = None
        if request.temperature is not None:
            options = {"temperature": request.temperature}

        try:
            raw_response = self.client.chat(
                model=self.model,
                messages=messages,
                stream=False,
                options=options,
                keep_alive=self.keep_alive,
            )
        except Exception as error:
            raise AIProviderError(f"Ollama request failed: {error}") from error

        content = self._read_message_content(raw_response)
        if not content.strip():
            raise AIProviderError("Ollama returned an empty assistant response.")

        response_model = self._read_value(raw_response, "model", default=self.model)

        return ChatResponse(
            message=ChatMessage(role=ChatRole.ASSISTANT, content=content),
            model=str(response_model),
            done=bool(self._read_value(raw_response, "done", default=True)),
            prompt_tokens=self._read_optional_int(raw_response, "prompt_eval_count"),
            completion_tokens=self._read_optional_int(raw_response, "eval_count"),
            total_duration_ns=self._read_optional_int(raw_response, "total_duration"),
            metadata=self._build_metadata(raw_response),
        )

    def stream_chat(self, request: ChatRequest) -> Iterator[str]:
        """Yield a chat completion incrementally through Ollama."""

        messages = [message.to_provider_dict() for message in request.messages]
        options: dict[str, object] | None = None
        if request.temperature is not None:
            options = {"temperature": request.temperature}

        self._last_stream_metadata = {}
        try:
            raw_stream = self.client.chat(
                model=self.model,
                messages=messages,
                stream=True,
                options=options,
                keep_alive=self.keep_alive,
            )
        except Exception as error:
            raise AIProviderError(f"Ollama request failed: {error}") from error

        if isinstance(raw_stream, (str, bytes)) or not isinstance(raw_stream, Iterable):
            raise AIProviderError("Ollama streaming response is not iterable.")

        emitted = False
        try:
            for raw_response in raw_stream:
                self._capture_stream_metadata(raw_response)
                content = self._read_message_content(raw_response)
                if not content:
                    continue
                emitted = True
                yield content
        except AIProviderError:
            raise
        except Exception as error:
            raise AIProviderError(f"Ollama streaming request failed: {error}") from error

        if not emitted:
            raise AIProviderError("Ollama returned an empty assistant response.")

    def _capture_stream_metadata(self, response: object) -> None:
        metadata = self._build_metadata(response)
        for key in (
            "model",
            "done",
            "total_duration",
            "prompt_eval_count",
            "eval_count",
        ):
            value = self._read_value(response, key, default=None)
            if value is not None:
                metadata[key] = value
        if metadata:
            self._last_stream_metadata.update(metadata)

    @classmethod
    def _read_message_content(cls, response: object) -> str:
        message = cls._read_value(response, "message", default=None)
        if message is None:
            raise AIProviderError("Ollama response does not contain a message.")

        content = cls._read_value(message, "content", default=None)
        if content is None:
            raise AIProviderError("Ollama response message has no content.")
        return str(content)

    @staticmethod
    def _read_value(source: object, key: str, default: object) -> object:
        if isinstance(source, Mapping):
            return source.get(key, default)
        return getattr(source, key, default)

    @classmethod
    def _read_optional_int(cls, response: object, key: str) -> int | None:
        value = cls._read_value(response, key, default=None)
        if value is None:
            return None
        if isinstance(value, (int, float, str, bytes, bytearray)):
            return int(value)
        raise AIProviderError(f"Ollama response field {key!r} is not an integer.")

    @classmethod
    def _build_metadata(cls, response: object) -> dict[str, object]:
        metadata: dict[str, object] = {}
        for key in (
            "created_at",
            "done_reason",
            "load_duration",
            "prompt_eval_duration",
            "eval_duration",
        ):
            value = cls._read_value(response, key, default=None)
            if value is not None:
                metadata[key] = value
        return metadata
