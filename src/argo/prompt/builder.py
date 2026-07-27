from collections.abc import Sequence

from argo.ai.models import ChatMessage, ChatRequest, ChatRole
from argo.conversation.models import ConversationMessage


class PromptBuilder:
    """Build provider-neutral AI requests."""

    def __init__(
        self,
        *,
        system_prompt: str = (
            "Sei ARGO, un assistente personale preciso, utile e affidabile."
        ),
        max_memories: int = 20,
        max_history_messages: int = 50,
        temperature: float | None = None,
    ) -> None:
        normalized_system_prompt = system_prompt.strip()

        if not normalized_system_prompt:
            raise ValueError("System prompt cannot be empty.")

        if max_memories < 0:
            raise ValueError("Maximum memories cannot be negative.")

        if max_history_messages < 0:
            raise ValueError(
                "Maximum history messages cannot be negative."
            )

        if temperature is not None and temperature < 0:
            raise ValueError(
                "Prompt builder temperature cannot be negative."
            )

        self._system_prompt = normalized_system_prompt
        self._max_memories = max_memories
        self._max_history_messages = max_history_messages
        self._temperature = temperature

    def build(
        self,
        history: Sequence[ConversationMessage],
        memories: Sequence[str] = (),
    ) -> ChatRequest:
        messages: list[ChatMessage] = [
            ChatMessage(
                role=ChatRole.SYSTEM,
                content=self._system_prompt,
            )
        ]

        memory_items = [
            memory.strip()
            for memory in memories
            if memory.strip()
        ]

        if self._max_memories:
            memory_items = memory_items[-self._max_memories :]
        else:
            memory_items = []

        if memory_items:
            memory_context = "\n".join(
                f"- {memory}"
                for memory in memory_items
            )

            messages.append(
                ChatMessage(
                    role=ChatRole.SYSTEM,
                    content=(
                        "Informazioni persistenti conosciute "
                        "sull'utente:\n"
                        f"{memory_context}\n\n"
                        "Usale solo quando sono pertinenti."
                    ),
                )
            )

        history_items = list(history)

        if self._max_history_messages:
            history_items = history_items[
                -self._max_history_messages :
            ]
        else:
            history_items = []

        for message in history_items:
            if message.role == ChatRole.SYSTEM:
                raise ValueError(
                    "Conversation history cannot contain system messages."
                )

            messages.append(
                ChatMessage(
                    role=message.role,
                    content=message.content,
                )
            )

        return ChatRequest.from_messages(
            messages=messages,
            temperature=self._temperature,
        )