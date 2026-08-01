from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from argo.agent.repository import AgentRunRepository
from argo.agent.service import AgentService
from argo.agent.tools import AgentTool, AgentToolRegistry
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
    agent: AgentService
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
        keep_alive=settings.ollama_keep_alive,
    )
    memory_retriever = MemoryRetriever()
    productivity = ProductivityService(ProductivityRepository(database))
    agent_tools = AgentToolRegistry()
    agent_tools.register(
        AgentTool(
            name="productivity.today",
            description="Return the daily overview for an ISO date in argument day.",
            handler=lambda arguments: productivity.render_day(
                date.fromisoformat(str(arguments.get("day")))
            ),
        )
    )
    agent_tools.register(
        AgentTool(
            name="productivity.open_tasks",
            description="List open local tasks. No arguments are required.",
            handler=lambda _arguments: [
                {
                    "id": task.id,
                    "title": task.title,
                    "priority": task.priority.value,
                    "due_date": task.due_date.isoformat() if task.due_date else None,
                }
                for task in productivity.repository.list_tasks()
            ],
        )
    )
    agent = AgentService(
        provider=provider,
        repository=AgentRunRepository(connection),
        tools=agent_tools,
    )
    chat = ChatService(
        repository=conversations,
        prompt_builder=PromptBuilder(
            max_memories=settings.prompt_max_memories,
            max_documents=settings.prompt_max_documents,
            max_history_messages=settings.prompt_max_history_messages,
        ),
        ai_provider=provider,
        memory_service=memory_service,
        memory_retriever=memory_retriever,
        knowledge_service=knowledge_service,
        knowledge_limit=settings.prompt_max_documents,
        knowledge_minimum_score=settings.prompt_knowledge_minimum_score,
        knowledge_score_window=settings.prompt_knowledge_score_window,
        knowledge_max_characters=settings.prompt_knowledge_max_characters,
        knowledge_skip_conversational=settings.prompt_knowledge_skip_conversational,
    )

    return Application(
        chat=chat,
        conversations=conversations,
        provider=provider,
        knowledge=knowledge_service,
        memory=memory_service,
        memory_retriever=memory_retriever,
        productivity=productivity,
        agent=agent,
        connection=connection,
        database_path=resolved_database_path,
    )
