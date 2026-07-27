import sqlite3
from pathlib import Path
from typing import Annotated

import typer

from argo.ai.providers.ollama import OllamaProvider
from argo.chat.service import ChatService
from argo.conversation.repository import ConversationRepository
from argo.memory.database import Database
from argo.memory.extractor import MemoryExtractor
from argo.memory.memory_repository import SemanticMemoryRepository
from argo.prompt.builder import PromptBuilder
from argo.services.memory_service import MemoryService

app = typer.Typer(
    name="argo",
    help="ARGO Personal AI Operating System.",
    no_args_is_help=True,
)

DEFAULT_DATABASE_PATH = Path.home() / ".argo" / "argo.db"


@app.callback()
def main() -> None:
    """ARGO Personal AI Operating System."""


def _create_chat_service(
    database_path: Path,
) -> tuple[
    ChatService,
    ConversationRepository,
    sqlite3.Connection,
]:
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(database_path) 

    conversation_repository = ConversationRepository(
        connection
    )

    memory_database = Database(database_path)
    memory_database.initialize()

    memory_repository = SemanticMemoryRepository(
        memory_database
    )

    memory_service = MemoryService(
        engine=MemoryExtractor(),
        repository=memory_repository,
    )

    service = ChatService(
        repository=conversation_repository,
        prompt_builder=PromptBuilder(),
        ai_provider=OllamaProvider(),
        memory_service=memory_service,
    )

    return (
        service,
        conversation_repository,
        connection,
    )


@app.command()
def chat(
    database: Annotated[
        Path,
        typer.Option(
            "--database",
            "-d",
            help="Percorso del database SQLite.",
        ),
    ] = DEFAULT_DATABASE_PATH,
) -> None:
    """Start an interactive ARGO chat session."""

    service, repository, connection = (
        _create_chat_service(database)
    )

    try:
        conversation = repository.create_conversation()

        typer.echo(
            "ARGO avviato. Scrivi /exit per uscire."
        )

        while True:
            try:
                content = typer.prompt("Tu")
            except (EOFError, KeyboardInterrupt):
                typer.echo()
                break

            normalized_content = content.strip()

            if normalized_content.lower() in {
                "/exit",
                "/quit",
                "exit",
                "quit",
            }:
                break

            if not normalized_content:
                continue

            response = service.send_message(
                conversation_id=conversation.id,
                user_message=normalized_content,
            )

            typer.echo(f"ARGO: {response.content}")
    finally:
        connection.close()


if __name__ == "__main__":
    app()