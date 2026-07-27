from argo.memory.repository import MemoryRepository


class ConversationService:
    """Manage the lifecycle of a conversation."""

    def __init__(self, repository: MemoryRepository) -> None:
        self.repository = repository
        self.conversation_id: int | None = None

    @property
    def id(self) -> int:
        return self._conversation_id()

    def start(self, title: str | None = None) -> int:
        self.conversation_id = self.repository.create_conversation(title)
        return self.conversation_id

    def resume(self, conversation_id: int) -> None:
        if not self.repository.conversation_exists(conversation_id):
            raise ValueError(f"Conversation {conversation_id} not found.")

        self.conversation_id = conversation_id

    def _conversation_id(self) -> int:
        if self.conversation_id is None:
            raise RuntimeError("No active conversation.")

        return self.conversation_id

    def add_user_message(self, content: str) -> None:
        self.repository.add_message(
            self._conversation_id(),
            "user",
            content,
        )

    def add_assistant_message(self, content: str) -> None:
        self.repository.add_message(
            self._conversation_id(),
            "assistant",
            content,
        )

    def messages(self) -> list[dict[str, str]]:
        return self.repository.get_messages(self._conversation_id())
