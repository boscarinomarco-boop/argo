from __future__ import annotations

from collections.abc import Iterator
from time import perf_counter

from argo.ai.models import ChatMessage, ChatRequest, ChatRole
from argo.ai.provider import AIProvider, StreamingAIProvider
from argo.chat.context_policy import KnowledgeQueryPolicy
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
        knowledge_score_window: float = 0.08,
        knowledge_max_characters: int = 2400,
        knowledge_skip_conversational: bool = True,
    ) -> None:
        if knowledge_limit < 1:
            raise ValueError("Knowledge limit must be greater than zero.")

        if not 0.0 <= knowledge_minimum_score <= 1.0:
            raise ValueError("Knowledge minimum score must be between 0 and 1.")

        if not 0.0 <= knowledge_score_window <= 1.0:
            raise ValueError("Knowledge score window must be between 0 and 1.")

        if knowledge_max_characters < 0:
            raise ValueError("Knowledge character budget cannot be negative.")

        self._repository = repository
        self._prompt_builder = prompt_builder
        self._ai_provider = ai_provider
        self._memory_service = memory_service
        self._memory_retriever = memory_retriever or MemoryRetriever()
        self._knowledge_service = knowledge_service
        self._knowledge_limit = knowledge_limit
        self._knowledge_minimum_score = knowledge_minimum_score
        self._knowledge_score_window = knowledge_score_window
        self._knowledge_max_characters = knowledge_max_characters
        self._knowledge_skip_conversational = knowledge_skip_conversational
        self._knowledge_policy = KnowledgeQueryPolicy()
        self._last_stream_metrics: dict[str, object] = {}

    @property
    def last_stream_metrics(self) -> dict[str, object]:
        """Return profiling information for the most recent streamed turn."""

        return dict(self._last_stream_metrics)

    def send_message(
        self,
        conversation_id: int,
        user_message: str,
        *,
        learn_memories: bool = True,
    ) -> ConversationMessage:
        request, metadata = self._prepare_request(
            conversation_id,
            user_message,
            learn_memories=learn_memories,
        )
        response = self._ai_provider.chat(request)

        metadata.update(
            {
                "model": response.model,
                "done": response.done,
            }
        )
        if response.prompt_tokens is not None:
            metadata["prompt_tokens"] = response.prompt_tokens
        if response.total_duration_ns is not None:
            metadata["total_duration_ns"] = response.total_duration_ns
        metadata.update(response.metadata)

        return self._repository.add_message(
            conversation_id=conversation_id,
            role=ChatRole.ASSISTANT,
            content=response.message.content,
            token_count=response.completion_tokens,
            metadata=metadata,
        )

    def stream_message(
        self,
        conversation_id: int,
        user_message: str,
        *,
        learn_memories: bool = True,
        response_instruction: str | None = None,
    ) -> Iterator[str]:
        """Yield assistant text while persisting one complete final message."""

        prepare_started = perf_counter()
        request, metadata = self._prepare_request(
            conversation_id,
            user_message,
            learn_memories=learn_memories,
        )
        prepare_seconds = perf_counter() - prepare_started
        if response_instruction and response_instruction.strip():
            request = ChatRequest(
                messages=request.messages
                + (
                    ChatMessage(
                        role=ChatRole.SYSTEM,
                        content=response_instruction.strip(),
                    ),
                ),
                temperature=request.temperature,
            )

        prompt_characters = sum(len(message.content) for message in request.messages)
        self._last_stream_metrics = {
            "prepare_seconds": prepare_seconds,
            "prompt_messages": len(request.messages),
            "prompt_characters": prompt_characters,
            "retrieved_memories": metadata.get("retrieved_memories", 0),
            "retrieved_knowledge": metadata.get("retrieved_knowledge", 0),
            "knowledge_policy": metadata.get("knowledge_policy", "n/d"),
            "knowledge_characters": metadata.get("knowledge_characters", 0),
            "knowledge_effective_threshold": metadata.get(
                "knowledge_effective_threshold",
                "n/d",
            ),
        }

        chunks: list[str] = []
        if isinstance(self._ai_provider, StreamingAIProvider):
            stream = self._ai_provider.stream_chat(request)
        else:
            stream = iter((self._ai_provider.chat(request).message.content,))

        for chunk in stream:
            if not chunk:
                continue
            chunks.append(chunk)
            yield chunk

        content = "".join(chunks).strip()
        if not content:
            raise RuntimeError("AI provider returned an empty streamed response.")

        provider_stream_metadata = getattr(
            self._ai_provider,
            "last_stream_metadata",
            {},
        )
        if isinstance(provider_stream_metadata, dict):
            self._last_stream_metrics.update(provider_stream_metadata)

        metadata.update(
            {
                "model": getattr(self._ai_provider, "model", "unknown"),
                "done": True,
                "streamed": True,
                "stream_profile": dict(self._last_stream_metrics),
            }
        )
        self._repository.add_message(
            conversation_id=conversation_id,
            role=ChatRole.ASSISTANT,
            content=content,
            metadata=metadata,
        )

    def _prepare_request(
        self,
        conversation_id: int,
        user_message: str,
        *,
        learn_memories: bool,
    ) -> tuple[ChatRequest, dict[str, object]]:
        normalized_message = user_message.strip()
        if not normalized_message:
            raise ValueError("User message cannot be empty.")

        self._repository.add_message(
            conversation_id=conversation_id,
            role=ChatRole.USER,
            content=normalized_message,
        )
        if learn_memories:
            self._memory_service.learn(
                text=normalized_message,
                source_conversation_id=conversation_id,
            )

        history = self._repository.messages(conversation_id=conversation_id)
        relevant_memories = self._memory_retriever.retrieve(
            query=normalized_message,
            memories=self._memory_service.all(),
        )
        memory_context = [memory.to_text() for memory in relevant_memories]

        knowledge_context: list[str] = []
        knowledge_sources: list[dict[str, object]] = []
        retrieved_knowledge = 0
        knowledge_characters = 0
        effective_threshold: float | None = None
        knowledge_decision = self._knowledge_policy.decide(normalized_message)
        should_retrieve = (
            self._knowledge_service is not None
            and self._knowledge_max_characters > 0
            and (not self._knowledge_skip_conversational or knowledge_decision.enabled)
        )
        if should_retrieve and self._knowledge_service is not None:
            ranked_chunks = self._knowledge_service.search_ranked(
                normalized_message,
                limit=self._knowledge_limit,
                minimum_score=self._knowledge_minimum_score,
            )
            if ranked_chunks:
                best_score = ranked_chunks[0].score
                effective_threshold = max(
                    self._knowledge_minimum_score,
                    best_score - self._knowledge_score_window,
                )
                selected = [
                    result for result in ranked_chunks if result.score >= effective_threshold
                ][: self._knowledge_limit]

                remaining = self._knowledge_max_characters
                for result in selected:
                    content = result.chunk.content.strip()
                    if not content or remaining <= 0:
                        break
                    clipped = content[:remaining]
                    if len(clipped) < len(content):
                        clipped = clipped.rstrip() + "…"
                    citation_id = f"K{len(knowledge_context) + 1}"
                    knowledge_context.append(
                        self._format_knowledge_chunk(
                            citation_id=citation_id,
                            content=clipped,
                            score=result.score,
                            source_uri=result.chunk.metadata.get("source_uri"),
                            page_number=result.chunk.page_number,
                        )
                    )
                    knowledge_sources.append(
                        self._build_knowledge_source(
                            citation_id=citation_id,
                            knowledge_item_id=result.chunk.knowledge_item_id,
                            chunk_index=result.chunk.chunk_index,
                            score=result.score,
                            source_uri=result.chunk.metadata.get("source_uri"),
                            page_number=result.chunk.page_number,
                        )
                    )
                    knowledge_characters += len(clipped)
                    remaining -= len(clipped)

                retrieved_knowledge = len(knowledge_context)

        request = self._prompt_builder.build(
            history=history,
            memories=memory_context,
            documents=knowledge_context,
        )
        metadata: dict[str, object] = {
            "retrieved_memories": len(relevant_memories),
            "retrieved_knowledge": retrieved_knowledge,
            "knowledge_sources": knowledge_sources,
            "knowledge_policy": (
                knowledge_decision.reason
                if self._knowledge_skip_conversational
                else "forced-enabled"
            ),
            "knowledge_characters": knowledge_characters,
            "knowledge_effective_threshold": (
                round(effective_threshold, 3) if effective_threshold is not None else None
            ),
        }
        return request, metadata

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
