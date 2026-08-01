import sqlite3
from collections.abc import Sequence
from typing import cast

from argo.ai.models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ChatRole,
)
from argo.chat.service import ChatService
from argo.conversation.repository import ConversationRepository
from argo.knowledge.models import KnowledgeChunk
from argo.knowledge.retriever import RankedKnowledgeChunk
from argo.knowledge.service import KnowledgeService
from argo.memory.models import Memory
from argo.prompt.builder import PromptBuilder
from argo.services.memory_service import MemoryService


class CapturingAIProvider:
    def __init__(self) -> None:
        self.last_request: ChatRequest | None = None

    def chat(self, request: ChatRequest) -> ChatResponse:
        self.last_request = request

        return ChatResponse(
            message=ChatMessage(
                role=ChatRole.ASSISTANT,
                content="La data del festival è il 9 settembre 2026.",
            ),
            model="test-model",
            prompt_tokens=42,
            completion_tokens=11,
        )


class StubMemoryService:
    def learn(
        self,
        text: str,
        source_conversation_id: int | None = None,
    ) -> list[Memory]:
        return []

    def all(self) -> list[Memory]:
        return []


class StubKnowledgeService:
    def __init__(
        self,
        results: Sequence[RankedKnowledgeChunk],
    ) -> None:
        self._results = list(results)
        self.last_query: str | None = None
        self.last_limit: int | None = None
        self.last_minimum_score: float | None = None

    def search_ranked(
        self,
        query: str,
        *,
        limit: int = 10,
        minimum_score: float = 0.0,
    ) -> list[RankedKnowledgeChunk]:
        self.last_query = query
        self.last_limit = limit
        self.last_minimum_score = minimum_score

        return self._results[:limit]


def test_send_message_injects_ranked_knowledge_into_prompt() -> None:
    connection = sqlite3.connect(":memory:")
    repository = ConversationRepository(connection)
    conversation = repository.create_conversation("Festival")
    provider = CapturingAIProvider()
    knowledge_service = StubKnowledgeService(
        [
            RankedKnowledgeChunk(
                chunk=KnowledgeChunk(
                    knowledge_item_id=1,
                    chunk_index=0,
                    content=(
                        "Il festival ARGO si terrà il 9 settembre 2026 "
                        "e avrà una capienza di 7.500 persone."
                    ),
                    page_number=3,
                    metadata={
                        "source_uri": "festival-plan.txt",
                    },
                    embedding=[1.0, 0.0],
                ),
                score=0.92,
            )
        ]
    )
    service = ChatService(
        repository=repository,
        prompt_builder=PromptBuilder(),
        ai_provider=provider,
        memory_service=cast(MemoryService, StubMemoryService()),
        knowledge_service=cast(KnowledgeService, knowledge_service),
        knowledge_limit=3,
        knowledge_minimum_score=0.4,
    )

    response = service.send_message(
        conversation_id=conversation.id,
        user_message="Quando si terrà il festival?",
    )

    assert knowledge_service.last_query == "Quando si terrà il festival?"
    assert knowledge_service.last_limit == 3
    assert knowledge_service.last_minimum_score == 0.4

    assert provider.last_request is not None
    system_messages = [
        message.content
        for message in provider.last_request.messages
        if message.role == ChatRole.SYSTEM
    ]
    knowledge_prompt = next(content for content in system_messages if "knowledge base" in content)

    assert "Il festival ARGO si terrà il 9 settembre 2026" in knowledge_prompt
    assert "[K1 | similarità=0.920" in knowledge_prompt
    assert "fonte=festival-plan.txt" in knowledge_prompt
    assert "pagina=3" in knowledge_prompt
    assert '<documento indice="1">' in knowledge_prompt
    assert "formato [K1], [K2]" in knowledge_prompt

    assert response.content == "La data del festival è il 9 settembre 2026."
    assert response.metadata["retrieved_knowledge"] == 1
    assert response.metadata["knowledge_sources"] == [
        {
            "citation_id": "K1",
            "knowledge_item_id": 1,
            "chunk_index": 0,
            "score": 0.92,
            "source_uri": "festival-plan.txt",
            "page_number": 3,
        }
    ]
    assert response.metadata["retrieved_memories"] == 0
    assert response.metadata["model"] == "test-model"
    assert response.metadata["prompt_tokens"] == 42


def test_conversational_message_skips_knowledge_retrieval() -> None:
    connection = sqlite3.connect(":memory:")
    repository = ConversationRepository(connection)
    conversation = repository.create_conversation("Conversazione")
    provider = CapturingAIProvider()
    knowledge_service = StubKnowledgeService([])
    service = ChatService(
        repository=repository,
        prompt_builder=PromptBuilder(),
        ai_provider=provider,
        memory_service=cast(MemoryService, StubMemoryService()),
        knowledge_service=cast(KnowledgeService, knowledge_service),
        knowledge_skip_conversational=True,
    )

    response = service.send_message(
        conversation_id=conversation.id,
        user_message="Ciao",
    )

    assert knowledge_service.last_query is None
    assert response.metadata["retrieved_knowledge"] == 0
    assert response.metadata["knowledge_policy"] == "conversational"
