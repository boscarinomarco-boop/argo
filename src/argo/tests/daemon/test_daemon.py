from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from argo.daemon.server import DaemonService


@dataclass
class FakeProvider:
    model: str = "test-model"
    keep_alive: str = "30m"

    @property
    def warmup_metadata(self) -> dict[str, object]:
        return {"load_duration": 1}

    def status(self) -> tuple[bool, str]:
        return True, "Ollama disponibile"


@dataclass
class FakeConversation:
    id: int


class FakeConversations:
    def create_conversation(self, title: str) -> FakeConversation:
        assert title == "Daemon session"
        return FakeConversation(7)

    def get_conversation(self, conversation_id: int) -> FakeConversation:
        return FakeConversation(conversation_id)


@dataclass
class FakeResponse:
    content: str


class FakeChat:
    @property
    def last_stream_metrics(self) -> dict[str, object]:
        return {"prompt_messages": 3}

    def send_message(self, conversation_id: int, message: str) -> FakeResponse:
        return FakeResponse(f"{conversation_id}:{message}")

    def stream_message(
        self,
        conversation_id: int,
        message: str,
        *,
        response_instruction: str | None = None,
    ) -> Iterator[str]:
        assert response_instruction == "breve"
        yield f"{conversation_id}:"
        yield message


@dataclass
class FakeApplication:
    provider: FakeProvider
    conversations: FakeConversations
    chat: FakeChat
    database_path: Path


def build_service() -> DaemonService:
    application: Any = FakeApplication(
        provider=FakeProvider(),
        conversations=FakeConversations(),
        chat=FakeChat(),
        database_path=Path("/tmp/argo.db"),
    )
    return DaemonService(application)


def test_health_exposes_runtime_information() -> None:
    health = build_service().health()
    assert health["status"] == "ok"
    assert health["model"] == "test-model"


def test_chat_creates_conversation_when_missing() -> None:
    response = build_service().chat({"message": "ciao"})
    assert response == {"conversation_id": 7, "response": "7:ciao"}


def test_chat_rejects_empty_message() -> None:
    with pytest.raises(ValueError, match="message"):
        build_service().chat({"message": "  "})


def test_chat_stream_emits_start_chunks_and_done() -> None:
    events = list(build_service().chat_stream({"message": "ciao", "response_instruction": "breve"}))
    assert events == [
        {"type": "start", "conversation_id": 7},
        {"type": "chunk", "content": "7:"},
        {"type": "chunk", "content": "ciao"},
        {"type": "metrics", "metrics": {"prompt_messages": 3}},
        {"type": "done", "conversation_id": 7},
    ]
