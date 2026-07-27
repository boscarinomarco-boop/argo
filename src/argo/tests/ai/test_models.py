import pytest

from argo.ai.models import (
    ChatMessage,
    ChatRequest,
    ChatRole,
)


def test_chat_message_converts_to_provider_dict() -> None:
    message = ChatMessage(
        role=ChatRole.USER,
        content="Ciao ARGO.",
    )

    assert message.to_provider_dict() == {
        "role": "user",
        "content": "Ciao ARGO.",
    }


def test_chat_message_rejects_empty_content() -> None:
    with pytest.raises(
        ValueError,
        match="Chat message content cannot be empty",
    ):
        ChatMessage(
            role=ChatRole.USER,
            content="   ",
        )


def test_chat_request_from_messages_creates_tuple() -> None:
    messages = [
        ChatMessage(
            role=ChatRole.SYSTEM,
            content="Sei ARGO.",
        ),
        ChatMessage(
            role=ChatRole.USER,
            content="Ciao.",
        ),
    ]

    request = ChatRequest.from_messages(
        messages,
        temperature=0.4,
    )

    assert request.messages == tuple(messages)
    assert request.temperature == 0.4


def test_chat_request_rejects_empty_messages() -> None:
    with pytest.raises(
        ValueError,
        match="must contain at least one message",
    ):
        ChatRequest(messages=())


def test_chat_request_rejects_negative_temperature() -> None:
    with pytest.raises(
        ValueError,
        match="temperature cannot be negative",
    ):
        ChatRequest(
            messages=(
                ChatMessage(
                    role=ChatRole.USER,
                    content="Ciao.",
                ),
            ),
            temperature=-0.1,
        )
