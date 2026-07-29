import sqlite3
from pathlib import Path
from typing import Annotated

import typer

from argo.ai.providers.ollama import OllamaProvider
from argo.chat.service import ChatService
from argo.cli.knowledge import app as knowledge_app
from argo.conversation.models import Conversation
from argo.conversation.repository import (
    ConversationNotFoundError,
    ConversationRepository,
)
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.service import KnowledgeService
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

app.add_typer(
    knowledge_app,
    name="knowledge",
)
DEFAULT_DATABASE_PATH = Path.home() / ".argo" / "argo.db"

_EXIT_COMMANDS = {
    "/exit",
    "/quit",
    "exit",
    "quit",
}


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

    knowledge_repository = KnowledgeRepository(
        memory_database
    )
    knowledge_service = KnowledgeService(
        repository=knowledge_repository,
    )

    service = ChatService(
        repository=conversation_repository,
        prompt_builder=PromptBuilder(),
        ai_provider=OllamaProvider(),
        memory_service=memory_service,
        knowledge_service=knowledge_service,
    )

    return (
        service,
        conversation_repository,
        connection,
    )


def _print_help() -> None:
    typer.echo(
        "\n".join(
            [
                "",
                "Comandi disponibili:",
                "/new [titolo]       Crea una nuova conversazione",
                "/list               Elenca le conversazioni attive",
                "/list all           Include le conversazioni archiviate",
                "/switch <id>        Passa a una conversazione",
                "/rename <titolo>    Rinomina la conversazione corrente",
                "/archive            Archivia la conversazione corrente",
                "/restore <id>       Ripristina una conversazione archiviata",
                "/delete             Elimina la conversazione corrente",
                "/clear              Elimina i messaggi della conversazione",
                "/current            Mostra la conversazione corrente",
                "/help               Mostra questo elenco",
                "/exit               Esce da ARGO",
                "",
            ]
        )
    )


def _print_conversation(
    conversation: Conversation,
    *,
    current_id: int | None = None,
) -> None:
    marker = "*" if conversation.id == current_id else " "
    status = "archiviata" if conversation.archived else "attiva"

    typer.echo(
        f"{marker} {conversation.id}: "
        f"{conversation.title} [{status}]"
    )


def _print_conversations(
    repository: ConversationRepository,
    *,
    current_id: int,
    include_archived: bool = False,
) -> None:
    conversations = repository.list_conversations(
        include_archived=include_archived,
    )

    if not conversations:
        typer.echo("Nessuna conversazione trovata.")
        return

    typer.echo("Conversazioni:")

    for conversation in conversations:
        _print_conversation(
            conversation,
            current_id=current_id,
        )


def _print_history(
    repository: ConversationRepository,
    conversation_id: int,
) -> None:
    messages = repository.messages(
        conversation_id=conversation_id,
    )

    if not messages:
        return

    typer.echo()

    for message in messages:
        speaker = (
            "Tu"
            if message.role.value == "user"
            else "ARGO"
        )

        typer.echo(f"{speaker}: {message.content}")

    typer.echo()


def _parse_conversation_id(value: str) -> int | None:
    try:
        conversation_id = int(value)
    except ValueError:
        typer.echo("L'id deve essere un numero intero.")
        return None

    if conversation_id <= 0:
        typer.echo("L'id deve essere positivo.")
        return None

    return conversation_id


def _handle_command(
    command: str,
    *,
    repository: ConversationRepository,
    current_conversation: Conversation,
) -> tuple[Conversation, bool]:
    parts = command.split(
        maxsplit=1,
    )

    command_name = parts[0].lower()
    argument = parts[1].strip() if len(parts) > 1 else ""

    if command_name in _EXIT_COMMANDS:
        return current_conversation, True

    if command_name == "/help":
        _print_help()
        return current_conversation, False

    if command_name == "/current":
        _print_conversation(
            current_conversation,
            current_id=current_conversation.id,
        )
        return current_conversation, False

    if command_name == "/list":
        include_archived = argument.lower() == "all"

        _print_conversations(
            repository,
            current_id=current_conversation.id,
            include_archived=include_archived,
        )

        return current_conversation, False

    if command_name == "/new":
        title = argument or "Nuova conversazione"
        conversation = repository.create_conversation(
            title=title,
        )

        typer.echo(
            f"Nuova conversazione: "
            f"{conversation.id} — {conversation.title}"
        )

        return conversation, False

    if command_name == "/switch":
        if not argument:
            typer.echo("Uso: /switch <id>")
            return current_conversation, False

        conversation_id = _parse_conversation_id(argument)

        if conversation_id is None:
            return current_conversation, False

        try:
            conversation = repository.get_conversation(
                conversation_id
            )
        except ConversationNotFoundError:
            typer.echo(
                f"Conversazione {conversation_id} non trovata."
            )
            return current_conversation, False

        if conversation.archived:
            typer.echo(
                "La conversazione è archiviata. "
                "Usa /restore <id>."
            )
            return current_conversation, False

        typer.echo(
            f"Conversazione attiva: "
            f"{conversation.id} — {conversation.title}"
        )

        _print_history(
            repository,
            conversation.id,
        )

        return conversation, False

    if command_name == "/rename":
        if not argument:
            typer.echo("Uso: /rename <titolo>")
            return current_conversation, False

        conversation = repository.rename_conversation(
            conversation_id=current_conversation.id,
            title=argument,
        )

        typer.echo(
            f"Conversazione rinominata: "
            f"{conversation.title}"
        )

        return conversation, False

    if command_name == "/archive":
        repository.archive_conversation(
            current_conversation.id
        )

        conversation = repository.create_conversation()

        typer.echo(
            "Conversazione archiviata. "
            f"Nuova conversazione: {conversation.id}"
        )

        return conversation, False

    if command_name == "/restore":
        if not argument:
            typer.echo("Uso: /restore <id>")
            return current_conversation, False

        conversation_id = _parse_conversation_id(argument)

        if conversation_id is None:
            return current_conversation, False

        try:
            restored = repository.restore_conversation(
                conversation_id
            )
        except ConversationNotFoundError:
            typer.echo(
                f"Conversazione {conversation_id} non trovata."
            )
            return current_conversation, False

        typer.echo(
            f"Conversazione ripristinata: "
            f"{restored.id} — {restored.title}"
        )

        return current_conversation, False

    if command_name == "/delete":
        confirmed = typer.confirm(
            f"Eliminare definitivamente "
            f"'{current_conversation.title}'?"
        )

        if not confirmed:
            typer.echo("Eliminazione annullata.")
            return current_conversation, False

        repository.delete_conversation(
            current_conversation.id
        )

        conversation = repository.create_conversation()

        typer.echo(
            "Conversazione eliminata. "
            f"Nuova conversazione: {conversation.id}"
        )

        return conversation, False

    if command_name == "/clear":
        confirmed = typer.confirm(
            "Eliminare tutti i messaggi "
            "della conversazione corrente?"
        )

        if not confirmed:
            typer.echo("Operazione annullata.")
            return current_conversation, False

        deleted_messages = repository.clear_messages(
            current_conversation.id
        )

        current_conversation = repository.get_conversation(
            current_conversation.id
        )

        typer.echo(
            f"Messaggi eliminati: {deleted_messages}"
        )

        return current_conversation, False

    typer.echo(
        "Comando sconosciuto. Usa /help."
    )

    return current_conversation, False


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
    conversation_id: Annotated[
        int | None,
        typer.Option(
            "--conversation",
            "-c",
            help="Id della conversazione da riprendere.",
        ),
    ] = None,
) -> None:
    """Start an interactive ARGO chat session."""

    service, repository, connection = (
        _create_chat_service(database)
    )

    try:
        if conversation_id is None:
            conversation = repository.create_conversation()
        else:
            try:
                conversation = repository.get_conversation(
                    conversation_id
                )
            except ConversationNotFoundError:
                typer.echo(
                    f"Conversazione {conversation_id} non trovata.",
                    err=True,
                )
                raise typer.Exit(code=1) from None

            if conversation.archived:
                typer.echo(
                    "La conversazione richiesta è archiviata.",
                    err=True,
                )
                raise typer.Exit(code=1)

        typer.echo(
            f"ARGO avviato — conversazione "
            f"{conversation.id}: {conversation.title}"
        )
        typer.echo(
            "Scrivi /help per i comandi."
        )

        _print_history(
            repository,
            conversation.id,
        )

        while True:
            try:
                content = typer.prompt("Tu")
            except (EOFError, KeyboardInterrupt):
                typer.echo()
                break

            normalized_content = content.strip()

            if not normalized_content:
                continue

            if normalized_content.startswith("/"):
                conversation, should_exit = _handle_command(
                    normalized_content,
                    repository=repository,
                    current_conversation=conversation,
                )

                if should_exit:
                    break

                continue

            if normalized_content.lower() in {
                "exit",
                "quit",
            }:
                break

            try:
                response = service.send_message(
                    conversation_id=conversation.id,
                    user_message=normalized_content,
                )
            except Exception as error:
                typer.echo(
                    f"Errore: {error}",
                    err=True,
                )
                continue

            conversation = repository.get_conversation(
                conversation.id
            )

            typer.echo(
                f"ARGO: {response.content}"
            )
    finally:
        connection.close()


if __name__ == "__main__":
    app()