from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from argo.ai.provider import AIProviderError
from argo.application import Application, create_application
from argo.config import settings
from argo.conversation.models import Conversation
from argo.conversation.repository import ConversationNotFoundError, ConversationRepository

app = typer.Typer(
    name="argo",
    help="ARGO Personal AI Operating System.",
    no_args_is_help=True,
)

_EXIT_COMMANDS = {"/exit", "/quit", "exit", "quit"}


@app.callback()
def main() -> None:
    """ARGO Personal AI Operating System."""


def _open_application(database: Path, model: str, host: str) -> Application:
    try:
        return create_application(database_path=database, model=model, host=host)
    except Exception as error:
        typer.echo(f"Impossibile avviare ARGO: {error}", err=True)
        raise typer.Exit(code=1) from None


def _resolve_conversation(
    repository: ConversationRepository,
    conversation_id: int | None,
) -> Conversation:
    if conversation_id is None:
        return repository.create_conversation()

    try:
        conversation = repository.get_conversation(conversation_id)
    except ConversationNotFoundError:
        typer.echo(f"Conversazione {conversation_id} non trovata.", err=True)
        raise typer.Exit(code=1) from None

    if conversation.archived:
        typer.echo("La conversazione richiesta è archiviata.", err=True)
        raise typer.Exit(code=1)

    return conversation


def _print_help() -> None:
    typer.echo(
        "\n".join(
            [
                "",
                "Comandi disponibili:",
                "/help            Mostra questo elenco",
                "/status          Verifica Ollama, modello e sessione",
                "/clear           Elimina la cronologia corrente",
                "/exit            Esce da ARGO",
                "",
            ]
        )
    )


def _print_status(application: Application, conversation: Conversation) -> None:
    available, message = application.provider.status()
    marker = "OK" if available else "ERRORE"
    typer.echo(f"[{marker}] {message}")
    typer.echo(f"Database: {application.database_path}")
    typer.echo(f"Sessione: {conversation.id} — {conversation.title}")
    typer.echo(f"Messaggi: {len(application.conversations.messages(conversation.id))}")


def _handle_command(
    command: str,
    *,
    application: Application,
    conversation: Conversation,
) -> bool:
    normalized = command.strip().lower()
    if normalized in _EXIT_COMMANDS:
        return True
    if normalized == "/help":
        _print_help()
        return False
    if normalized == "/status":
        _print_status(application, conversation)
        return False
    if normalized == "/clear":
        deleted = application.conversations.clear_messages(conversation.id)
        typer.echo(f"Cronologia eliminata: {deleted} messaggi.")
        return False

    typer.echo("Comando sconosciuto. Usa /help.")
    return False


def _send(application: Application, conversation: Conversation, content: str) -> str:
    try:
        return application.chat.send_message(
            conversation_id=conversation.id,
            user_message=content,
        ).content
    except AIProviderError as error:
        typer.echo(f"Errore Ollama: {error}", err=True)
        raise typer.Exit(code=2) from None
    except Exception as error:
        typer.echo(f"Errore ARGO: {error}", err=True)
        raise typer.Exit(code=1) from None


@app.command()
def ask(
    question: Annotated[str, typer.Argument(help="Domanda da inviare ad ARGO.")],
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Ask one question and print the answer."""

    application = _open_application(database, model, host)
    try:
        conversation = application.conversations.create_conversation(title="Domanda singola")
        typer.echo(_send(application, conversation, question))
    finally:
        application.close()


@app.command()
def chat(
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
    conversation_id: Annotated[int | None, typer.Option("--conversation", "-c")] = None,
) -> None:
    """Start an interactive, persistent ARGO chat session."""

    application = _open_application(database, model, host)
    try:
        conversation = _resolve_conversation(application.conversations, conversation_id)
        typer.echo(f"ARGO — sessione {conversation.id} — modello {application.provider.model}")
        typer.echo("Scrivi /help per i comandi.")

        for message in application.conversations.messages(conversation.id):
            speaker = "Tu" if message.role.value == "user" else "ARGO"
            typer.echo(f"{speaker}: {message.content}")

        while True:
            try:
                content = typer.prompt("Tu").strip()
            except (EOFError, KeyboardInterrupt):
                typer.echo("\nSessione terminata.")
                break

            if not content:
                continue
            if content.startswith("/") or content.lower() in {"exit", "quit"}:
                if _handle_command(
                    content,
                    application=application,
                    conversation=conversation,
                ):
                    break
                continue

            try:
                answer = _send(application, conversation, content)
            except typer.Exit:
                continue
            typer.echo(f"ARGO: {answer}")
    finally:
        application.close()


if __name__ == "__main__":
    app()
