import sqlite3
from collections.abc import Iterator
from types import MappingProxyType

import pytest

from argo.ai.models import ChatRole
from argo.conversation.repository import (
    ConversationNotFoundError,
    ConversationRepository,
)


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    database = sqlite3.connect(":memory:")

    try:
        yield database
    finally:
        database.close()


@pytest.fixture
def repository(
    connection: sqlite3.Connection,
) -> ConversationRepository:
    return ConversationRepository(connection)


def test_create_conversation(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation(
        "Festival 2026"
    )

    assert conversation.id > 0
    assert conversation.title == "Festival 2026"
    assert conversation.archived is False
    assert conversation.updated_at >= conversation.created_at


def test_create_conversation_strips_title(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation(
        "   Album nuovo   "
    )

    assert conversation.title == "Album nuovo"


def test_create_conversation_rejects_empty_title(
    repository: ConversationRepository,
) -> None:
    with pytest.raises(
        ValueError,
        match="Conversation title cannot be empty",
    ):
        repository.create_conversation("   ")


def test_get_conversation(
    repository: ConversationRepository,
) -> None:
    created = repository.create_conversation("Business")

    loaded = repository.get_conversation(created.id)

    assert loaded == created


def test_get_missing_conversation(
    repository: ConversationRepository,
) -> None:
    with pytest.raises(
        ConversationNotFoundError,
        match="Conversation 999 does not exist",
    ):
        repository.get_conversation(999)


def test_list_conversations_excludes_archived(
    repository: ConversationRepository,
) -> None:
    first = repository.create_conversation("Prima")
    second = repository.create_conversation("Seconda")

    repository.archive_conversation(first.id)

    conversations = repository.list_conversations()

    assert conversations == [second]


def test_list_conversations_can_include_archived(
    repository: ConversationRepository,
) -> None:
    first = repository.create_conversation("Prima")
    second = repository.create_conversation("Seconda")

    repository.archive_conversation(first.id)

    conversations = repository.list_conversations(
        include_archived=True
    )
    conversation_ids = {
        conversation.id
        for conversation in conversations
    }

    assert conversation_ids == {
        first.id,
        second.id,
    }


def test_rename_conversation(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation(
        "Titolo iniziale"
    )

    renamed = repository.rename_conversation(
        conversation.id,
        "Titolo definitivo",
    )

    assert renamed.title == "Titolo definitivo"
    assert renamed.updated_at >= conversation.updated_at


def test_rename_missing_conversation(
    repository: ConversationRepository,
) -> None:
    with pytest.raises(
        ConversationNotFoundError,
        match="Conversation 999 does not exist",
    ):
        repository.rename_conversation(
            999,
            "Nuovo titolo",
        )


def test_archive_and_restore_conversation(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Archivio")

    archived = repository.archive_conversation(
        conversation.id
    )
    restored = repository.restore_conversation(
        conversation.id
    )

    assert archived.archived is True
    assert restored.archived is False


def test_delete_conversation(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Da eliminare")

    deleted = repository.delete_conversation(
        conversation.id
    )

    assert deleted is True

    with pytest.raises(ConversationNotFoundError):
        repository.get_conversation(conversation.id)


def test_delete_missing_conversation_returns_false(
    repository: ConversationRepository,
) -> None:
    assert repository.delete_conversation(999) is False


def test_add_user_message(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    message = repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Ciao ARGO.",
    )

    assert message.id > 0
    assert message.conversation_id == conversation.id
    assert message.role == ChatRole.USER
    assert message.content == "Ciao ARGO."
    assert message.token_count is None
    assert dict(message.metadata) == {}


def test_add_assistant_message_with_metadata(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    message = repository.add_message(
        conversation.id,
        ChatRole.ASSISTANT,
        "Ciao Marco.",
        token_count=12,
        metadata={
            "model": "llama3.2",
            "duration_ms": 150,
        },
    )

    assert message.token_count == 12
    assert dict(message.metadata) == {
        "duration_ms": 150,
        "model": "llama3.2",
    }


def test_message_metadata_is_immutable(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    message = repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Ciao.",
        metadata={"source": "cli"},
    )

    assert isinstance(message.metadata, MappingProxyType)

    with pytest.raises(TypeError):
        message.metadata["source"] = "web"  # type: ignore[index]


def test_add_message_strips_content(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    message = repository.add_message(
        conversation.id,
        ChatRole.USER,
        "   Messaggio   ",
    )

    assert message.content == "Messaggio"


def test_add_message_rejects_empty_content(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    with pytest.raises(
        ValueError,
        match="Message content cannot be empty",
    ):
        repository.add_message(
            conversation.id,
            ChatRole.USER,
            "   ",
        )


def test_add_message_rejects_system_role(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    with pytest.raises(
        ValueError,
        match=(
            "Persistent conversation messages "
            "cannot use the system role"
        ),
    ):
        repository.add_message(
            conversation.id,
            ChatRole.SYSTEM,
            "System prompt.",
        )


def test_add_message_rejects_negative_token_count(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    with pytest.raises(
        ValueError,
        match="Message token count cannot be negative",
    ):
        repository.add_message(
            conversation.id,
            ChatRole.USER,
            "Ciao.",
            token_count=-1,
        )


def test_add_message_rejects_invalid_metadata(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    with pytest.raises(
        ValueError,
        match=(
            "Message metadata must be JSON serializable"
        ),
    ):
        repository.add_message(
            conversation.id,
            ChatRole.USER,
            "Ciao.",
            metadata={"invalid": object()},
        )


def test_add_message_to_missing_conversation(
    repository: ConversationRepository,
) -> None:
    with pytest.raises(
        ConversationNotFoundError,
        match="Conversation 999 does not exist",
    ):
        repository.add_message(
            999,
            ChatRole.USER,
            "Ciao.",
        )


def test_messages_preserve_chronological_order(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    first = repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Prima domanda.",
    )
    second = repository.add_message(
        conversation.id,
        ChatRole.ASSISTANT,
        "Prima risposta.",
    )
    third = repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Seconda domanda.",
    )

    messages = repository.messages(conversation.id)

    assert messages == [
        first,
        second,
        third,
    ]


def test_count_messages(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Domanda.",
    )
    repository.add_message(
        conversation.id,
        ChatRole.ASSISTANT,
        "Risposta.",
    )

    assert repository.count_messages(conversation.id) == 2


def test_clear_messages(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Domanda.",
    )
    repository.add_message(
        conversation.id,
        ChatRole.ASSISTANT,
        "Risposta.",
    )

    deleted_count = repository.clear_messages(
        conversation.id
    )

    assert deleted_count == 2
    assert repository.messages(conversation.id) == []


def test_deleting_conversation_deletes_messages(
    repository: ConversationRepository,
    connection: sqlite3.Connection,
) -> None:
    conversation = repository.create_conversation("Chat")

    repository.add_message(
        conversation.id,
        ChatRole.USER,
        "Messaggio.",
    )

    repository.delete_conversation(conversation.id)

    row = connection.execute(
        """
        SELECT COUNT(*) AS message_count
        FROM messages
        WHERE conversation_id = ?
        """,
        (conversation.id,),
    ).fetchone()

    assert row is not None
    assert row[0] == 0


def test_add_messages_is_atomic(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    created = repository.add_messages(
        conversation.id,
        [
            (
                ChatRole.USER,
                "Domanda.",
                3,
                {"source": "cli"},
            ),
            (
                ChatRole.ASSISTANT,
                "Risposta.",
                5,
                {"model": "llama3.2"},
            ),
        ],
    )

    assert len(created) == 2
    assert repository.count_messages(conversation.id) == 2
    assert created[0].role == ChatRole.USER
    assert created[1].role == ChatRole.ASSISTANT


def test_add_messages_rolls_back_on_invalid_message(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    with pytest.raises(
        ValueError,
        match="Message content cannot be empty",
    ):
        repository.add_messages(
            conversation.id,
            [
                (
                    ChatRole.USER,
                    "Messaggio valido.",
                    None,
                    None,
                ),
                (
                    ChatRole.ASSISTANT,
                    "   ",
                    None,
                    None,
                ),
            ],
        )

    assert repository.count_messages(conversation.id) == 0


def test_messages_support_limit_and_offset(
    repository: ConversationRepository,
) -> None:
    conversation = repository.create_conversation("Chat")

    for index in range(5):
        repository.add_message(
            conversation.id,
            ChatRole.USER,
            f"Messaggio {index}.",
        )

    messages = repository.messages(
        conversation.id,
        limit=2,
        offset=1,
    )

    assert [
        message.content
        for message in messages
    ] == [
        "Messaggio 1.",
        "Messaggio 2.",
    ]


@pytest.mark.parametrize(
    ("limit", "offset", "expected_message"),
    [
        (-1, 0, "Limit cannot be negative"),
        (None, -1, "Offset cannot be negative"),
    ],
)
def test_messages_reject_invalid_pagination(
    repository: ConversationRepository,
    limit: int | None,
    offset: int,
    expected_message: str,
) -> None:
    conversation = repository.create_conversation("Chat")

    with pytest.raises(
        ValueError,
        match=expected_message,
    ):
        repository.messages(
            conversation.id,
            limit=limit,
            offset=offset,
        )