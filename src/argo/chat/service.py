from argo.ai.models import ChatRole
from argo.ai.provider import AIProvider
from argo.conversation.models import ConversationMessage
from argo.conversation.repository import ConversationRepository
from argo.knowledge.service import KnowledgeService
from argo.memory.retrieval import MemoryRetriever
from argo.prompt.builder import PromptBuilder
from argo.services.memory_service import MemoryService


class ChatService:
    """Coordinate conversation, memory, knowledge and AI responses."""

    def __init__(
        self,
        repository: ConversationRepository,
        prompt_builder: PromptBuilder,
        ai_provider: AIProvider,
        memory_service: MemoryService,
        memory_retriever: MemoryRetriever | None = None,
        knowledge_service: KnowledgeService | None = None,
        knowledge_limit: int = 5,
        knowledge_minimum_score: float = 0.35,
    ) -> None:
        if knowledge_limit < 1:
            raise ValueError(
                "Knowledge limit must be greater than zero."
            )

        if not 0.0 <= knowledge_minimum_score <= 1.0:
            raise ValueError(
                "Knowledge minimum score must be between 0 and 1."
            )

        self._repository = repository
        self._prompt_builder = prompt_builder
        self._ai_provider = ai_provider
        self._memory_service = memory_service
        self._memory_retriever = (
            memory_retriever or MemoryRetriever()
        )
        self._knowledge_service = knowledge_service
        self._knowledge_limit = knowledge_limit
        self._knowledge_minimum_score = (
            knowledge_minimum_score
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

        knowledge_context: list[str] = []
        knowledge_sources: list[dict[str, object]] = []
        retrieved_knowledge = 0

        if self._knowledge_service is not None:
            ranked_chunks = (
                self._knowledge_service.search_ranked(
                    normalized_message,
                    limit=self._knowledge_limit,
                    minimum_score=(
                        self._knowledge_minimum_score
                    ),
                )
            )

            retrieved_knowledge = len(ranked_chunks)

            knowledge_context = [
                self._format_knowledge_chunk(
                    citation_id=f"K{index}",
                    content=result.chunk.content,
                    score=result.score,
                    source_uri=result.chunk.metadata.get(
                        "source_uri"
                    ),
                    page_number=result.chunk.page_number,
                )
                for index, result in enumerate(
                    ranked_chunks,
                    start=1,
                )
            ]

            knowledge_sources = [
                self._build_knowledge_source(
                    citation_id=f"K{index}",
                    knowledge_item_id=result.chunk.knowledge_item_id,
                    chunk_index=result.chunk.chunk_index,
                    score=result.score,
                    source_uri=result.chunk.metadata.get(
                        "source_uri"
                    ),
                    page_number=result.chunk.page_number,
                )
                for index, result in enumerate(
                    ranked_chunks,
                    start=1,
                )
            ]

        request = self._prompt_builder.build(
            history=history,
            memories=memory_context,
            documents=knowledge_context,
        )

        response = self._ai_provider.chat(request)

        metadata: dict[str, object] = {
            "model": response.model,
            "done": response.done,
            "retrieved_memories": len(relevant_memories),
            "retrieved_knowledge": retrieved_knowledge,
            "knowledge_sources": knowledge_sources,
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

    @staticmethod
    def _format_knowledge_chunk(
        *,
        citation_id: str,
        content: str,
        score: float,
        source_uri: object,
        page_number: int | None,
    ) -> str:
        details = [citation_id, f"similarità={score:.3f}"]

        if isinstance(source_uri, str) and source_uri.strip():
            details.append(f"fonte={source_uri.strip()}")

        if page_number is not None:
            details.append(f"pagina={page_number}")

        header = " | ".join(details)

        return f"[{header}]\n{content.strip()}"

    @staticmethod
    def _build_knowledge_source(
        *,
        citation_id: str,
        knowledge_item_id: int,
        chunk_index: int,
        score: float,
        source_uri: object,
        page_number: int | None,
    ) -> dict[str, object]:
        source: dict[str, object] = {
            "citation_id": citation_id,
            "knowledge_item_id": knowledge_item_id,
            "chunk_index": chunk_index,
            "score": round(score, 6),
        }

        if isinstance(source_uri, str) and source_uri.strip():
            source["source_uri"] = source_uri.strip()

        if page_number is not None:
            source["page_number"] = page_number

        return source

