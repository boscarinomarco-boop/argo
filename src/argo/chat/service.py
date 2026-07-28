from argo.ai.models import ChatRole
from argo.ai.provider import AIProvider
from argo.conversation.models import ConversationMessage
from argo.conversation.repository import ConversationRepository
from argo.memory.retrieval import MemoryRetriever
from argo.prompt.builder import PromptBuilder
from argo.services.memory_service import MemoryService


class ChatService:
    """Coordinate conversation, memory and AI response generation."""

    def __init__(
        self,
        repository: ConversationRepository,
        prompt_builder: PromptBuilder,
        ai_provider: AIProvider,
        memory_service: MemoryService,
        memory_retriever: MemoryRetriever | None = None,
    ) -> None:
        self._repository = repository
        self._prompt_builder = prompt_builder
        self._ai_provider = ai_provider
        self._memory_service = memory_service
        self._memory_retriever = (
            memory_retriever or MemoryRetriever()
        )

    def send_message(
        self,
        conversation_id: int,
        user_message: str,
    ) -> ConversationMessage:
        normalized_message = user_message.strip()

        if not normalized_message:
            raise ValueError("User message cannot be empty.")

        self._repository.add_message(
            conversation_id=conversation_id,
            role=ChatRole.USER,
            content=normalized_message,
        )

        self._memory_service.learn(
            text=normalized_message,
            source_conversation_id=conversation_id,
        )

        history = self._repository.messages(
            conversation_id=conversation_id,
        )

        relevant_memories = self._memory_retriever.retrieve(
            query=normalized_message,
            memories=self._memory_service.all(),
        )

        memory_context = [
            memory.to_text()
            for memory in relevant_memories
        ]

        request = self._prompt_builder.build(
            history=history,
            memories=memory_context,
        )

        response = self._ai_provider.chat(request)

        metadata: dict[str, object] = {
            "model": response.model,
            "done": response.done,
            "retrieved_memories": len(relevant_memories),
        }

        if response.prompt_tokens is not None:
            metadata["prompt_tokens"] = response.prompt_tokens

        if response.total_duration_ns is not None:
            metadata["total_duration_ns"] = (
                response.total_duration_ns
            )

        metadata.update(response.metadata)

        return self._repository.add_message(
            conversation_id=conversation_id,
            role=ChatRole.ASSISTANT,
            content=response.message.content,
            token_count=response.completion_tokens,
            metadata=metadata,
        )