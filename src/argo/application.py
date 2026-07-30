from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from argo.ai.ollama_provider import OllamaProvider
from argo.chat.service import ChatService
from argo.config import settings
from argo.conversation.repository import ConversationRepository
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.service import KnowledgeService
from argo.memory.database import Database
from argo.memory.extractor import MemoryExtractor
from argo.memory.memory_repository import SemanticMemoryRepository
from argo.memory.retrieval import MemoryRetriever
from argo.productivity.repository import ProductivityRepository
from argo.productivity.service import ProductivityService
from argo.prompt.builder import PromptBuilder
from argo.services.memory_service import MemoryService


@dataclass(slots=True)
class Application:
    """Composition root resources used by the command-line application."""

    chat: ChatService
    conversations: ConversationRepository
    provider: OllamaProvider
    knowledge: KnowledgeService
    memory: MemoryService
    memory_retriever: MemoryRetriever
    productivity: ProductivityService
    connection: sqlite3.Connection
    database_path: Path

    def close(self) -> None:
        self.connection.close()


def create_application(
    *,
    database_path: Path | None = None,
    model: str | None = None,
    host: str | None = None,
) -> Application:
    """Build the concrete ARGO application once, without duplicate services."""

    resolved_database_path = database_path or settings.database_path
    resolved_database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(resolved_database_path)
    conversations = ConversationRepository(connection)

    database = Database(resolved_database_path)
    database.initialize()

    memory_repository = SemanticMemoryRepository(database)
    memory_service = MemoryService(
        engine=MemoryExtractor(),
        repository=memory_repository,
    )
    knowledge_service = KnowledgeService(
        repository=KnowledgeRepository(database),
    )
    provider = OllamaProvider(
        model=model or settings.ollama_model,
        host=host or settings.ollama_host,
    )
    memory_retriever = MemoryRetriever()
    productivity = ProductivityService(ProductivityRepository(database))
    chat = ChatService(
        repository=conversations,
        prompt_builder=PromptBuilder(),
        ai_provider=provider,
        memory_service=memory_service,
        memory_retriever=memory_retriever,
        knowledge_service=knowledge_service,
    )

    return Application(
        chat=chat,
        conversations=conversations,
        provider=provider,
        knowledge=knowledge_service,
        memory=memory_service,
        memory_retriever=memory_retriever,
        productivity=productivity,
        connection=connection,
        database_path=resolved_database_path,
    )
