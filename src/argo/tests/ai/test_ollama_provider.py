from dataclasses import dataclass

import pytest

from argo.ai.models import (
    ChatMessage,
    ChatRequest,
    ChatRole,
)
from argo.ai.ollama_provider import OllamaProvider
from argo.ai.provider import AIProvider, AIProviderError


@dataclass
class FakeOllamaMessage:
    content: str


@dataclass
class FakeOllamaResponse:
    message: FakeOllamaMessage
    model: str
    done: bool
    prompt_eval_count: int
    eval_count: int
    total_duration: int
    created_at: str
    load_duration: int


class FakeOllamaClient:
    def __init__(
        self,
        response: object | None = None,
        error: Exception | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, object]] = []

    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        stream: bool,
        options: dict[str, object] | None = None,
        keep_alive: str | int | None = None,
    ) -> object:
        self.calls.append(
            {
                "model": model,
                "messages": messages,
                "stream": stream,
                "options": options,
                "keep_alive": keep_alive,
            }
        )

        if self.error is not None:
            raise self.error

        if self.response is None:
            raise RuntimeError("Fake response has not been configured.")

        return self.response

    def generate(
        self,
        *,
        model: str,
        prompt: str,
        stream: bool,
        keep_alive: str | int | None = None,
    ) -> object:
        self.calls.append(
            {
                "generate_model": model,
                "prompt": prompt,
                "stream": stream,
                "keep_alive": keep_alive,
            }
        )
        if self.error is not None:
            raise self.error
        return self.response or {"total_duration": 1_000_000}


def create_request(
    temperature: float | None = None,
) -> ChatRequest:
    return ChatRequest(
        messages=(
            ChatMessage(
                role=ChatRole.SYSTEM,
                content="Sei ARGO.",
            ),
            ChatMessage(
                role=ChatRole.USER,
                content="Come mi chiamo?",
            ),
        ),
        temperature=temperature,
    )


def test_ollama_provider_satisfies_ai_provider_protocol() -> None:
    client = FakeOllamaClient(
        response={
            "message": {
                "content": "Ti chiami Marco.",
            }
        }
    )

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    assert isinstance(provider, AIProvider)


def test_chat_sends_provider_neutral_messages_to_ollama() -> None:
    client = FakeOllamaClient(
        response=FakeOllamaResponse(
            message=FakeOllamaMessage(content="Ti chiami Marco."),
            model="qwen3",
            done=True,
            prompt_eval_count=20,
            eval_count=5,
            total_duration=1_000_000,
            created_at="2026-07-27T10:00:00Z",
            load_duration=100_000,
        )
    )

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    response = provider.chat(create_request(temperature=0.3))

    assert client.calls == [
        {
            "model": "qwen3",
            "messages": [
                {
                    "role": "system",
                    "content": "Sei ARGO.",
                },
                {
                    "role": "user",
                    "content": "Come mi chiamo?",
                },
            ],
            "stream": False,
            "options": {
                "temperature": 0.3,
            },
            "keep_alive": "30m",
        }
    ]

    assert response.message == ChatMessage(
        role=ChatRole.ASSISTANT,
        content="Ti chiami Marco.",
    )
    assert response.model == "qwen3"
    assert response.done is True
    assert response.prompt_tokens == 20
    assert response.completion_tokens == 5
    assert response.total_duration_ns == 1_000_000
    assert response.metadata == {
        "created_at": "2026-07-27T10:00:00Z",
        "load_duration": 100_000,
    }


def test_chat_supports_dictionary_responses() -> None:
    client = FakeOllamaClient(
        response={
            "message": {
                "role": "assistant",
                "content": "Risposta dal dizionario.",
            },
            "model": "qwen3",
            "done": True,
            "prompt_eval_count": 10,
            "eval_count": 4,
        }
    )

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    response = provider.chat(create_request())

    assert response.message.content == ("Risposta dal dizionario.")
    assert response.prompt_tokens == 10
    assert response.completion_tokens == 4


def test_chat_omits_temperature_when_not_configured() -> None:
    client = FakeOllamaClient(
        response={
            "message": {
                "content": "Ciao Marco.",
            }
        }
    )

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    provider.chat(create_request())

    assert client.calls[0]["options"] is None


def test_chat_wraps_client_errors() -> None:
    client = FakeOllamaClient(error=ConnectionError("Ollama is not reachable."))

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    with pytest.raises(
        AIProviderError,
        match="Ollama request failed",
    ):
        provider.chat(create_request())


def test_chat_rejects_response_without_message() -> None:
    client = FakeOllamaClient(
        response={
            "model": "qwen3",
            "done": True,
        }
    )

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    with pytest.raises(
        AIProviderError,
        match="does not contain a message",
    ):
        provider.chat(create_request())


def test_chat_rejects_empty_response_content() -> None:
    client = FakeOllamaClient(
        response={
            "message": {
                "content": "   ",
            }
        }
    )

    provider = OllamaProvider(
        model="qwen3",
        client=client,
    )

    with pytest.raises(
        AIProviderError,
        match="empty assistant response",
    ):
        provider.chat(create_request())


def test_provider_rejects_empty_model_name() -> None:
    client = FakeOllamaClient()

    with pytest.raises(
        ValueError,
        match="Ollama model cannot be empty",
    ):
        OllamaProvider(
            model="   ",
            client=client,
        )


def test_status_reports_available_model() -> None:
    client = FakeOllamaClient()
    client.list = lambda: {"models": [{"model": "qwen3"}]}  # type: ignore[attr-defined]
    provider = OllamaProvider(model="qwen3", client=client)

    available, message = provider.status()

    assert available is True
    assert "qwen3" in message


def test_status_reports_missing_model() -> None:
    client = FakeOllamaClient()
    client.list = lambda: {"models": [{"model": "llama3.2"}]}  # type: ignore[attr-defined]
    provider = OllamaProvider(model="qwen3", client=client)

    available, message = provider.status()

    assert available is False
    assert "ollama pull qwen3" in message
