from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from argo.ai.models import ChatMessage, ChatRequest, ChatRole
from argo.ai.provider import AIProviderError
from argo.application import Application, create_application
from argo.config import settings
from argo.conversation.models import Conversation
from argo.conversation.repository import ConversationNotFoundError, ConversationRepository
from argo.memory.models import Memory, MemoryCategory
from argo.memory.retrieval import MemoryRetriever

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


def _send(
    application: Application,
    conversation: Conversation,
    content: str,
    *,
    learn_memories: bool = True,
) -> str:
    try:
        return application.chat.send_message(
            conversation_id=conversation.id,
            user_message=content,
            learn_memories=learn_memories,
        ).content
    except AIProviderError as error:
        typer.echo(f"Errore Ollama: {error}", err=True)
        raise typer.Exit(code=2) from None
    except Exception as error:
        typer.echo(f"Errore ARGO: {error}", err=True)
        raise typer.Exit(code=1) from None


def _print_ingestion_report(report: object) -> None:
    from argo.knowledge.ingestion import KnowledgeBatchResult

    if not isinstance(report, KnowledgeBatchResult):
        raise TypeError("Invalid ingestion report.")

    for result in report.imported:
        status = "duplicato" if result.duplicate else "importato"
        typer.echo(
            f"[{status}] {result.source_uri} — "
            f"{result.chunk_count} chunk, {result.character_count} caratteri"
        )

    for failure in report.failures:
        typer.echo(f"[errore] {failure.path}: {failure.error}", err=True)

    typer.echo(
        "Riepilogo: "
        f"{report.imported_count} importati, "
        f"{report.duplicate_count} duplicati, "
        f"{len(report.failures)} errori, "
        f"{report.skipped_files} ignorati "
        f"in {report.elapsed_seconds:.2f}s."
    )


def _summarize_document(application: Application, path: Path) -> str:
    document = application.knowledge.parse_file(path)
    request = ChatRequest(
        messages=(
            ChatMessage(
                role=ChatRole.SYSTEM,
                content=(
                    "Riassumi il documento in italiano in modo fedele e strutturato. "
                    "Evidenzia tesi, informazioni principali e conclusioni. "
                    "Non aggiungere fatti non presenti nel testo."
                ),
            ),
            ChatMessage(
                role=ChatRole.USER,
                content=f"Titolo: {document.title}\n\n{document.content}",
            ),
        )
    )
    return application.provider.chat(request).message.content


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
def ingest(
    path: Annotated[Path, typer.Argument(help="File o cartella da indicizzare.")],
    recursive: Annotated[
        bool,
        typer.Option("--recursive/--no-recursive", help="Scansiona le sottocartelle."),
    ] = True,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Index a document or a directory in the local knowledge base."""

    application = _open_application(database, model, host)
    try:
        report = application.knowledge.import_path(path, recursive=recursive)
        _print_ingestion_report(report)
        if report.failures:
            raise typer.Exit(code=1)
    except (FileNotFoundError, ValueError) as error:
        typer.echo(f"Errore ingestione: {error}", err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@app.command("search")
def search_knowledge(
    query: Annotated[str, typer.Argument(help="Testo da cercare nella conoscenza.")],
    limit: Annotated[int, typer.Option("--limit", "-n", min=1)] = 10,
    minimum_score: Annotated[
        float,
        typer.Option("--min-score", min=-1.0, max=1.0),
    ] = 0.45,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Search semantically in the local knowledge base."""

    application = _open_application(database, model, host)
    try:
        results = application.knowledge.search_ranked(
            query,
            limit=limit,
            minimum_score=minimum_score,
        )
        if not results:
            typer.echo("Nessun risultato sufficientemente rilevante.")
            return

        for index, result in enumerate(results, start=1):
            chunk = result.chunk
            item = application.knowledge.repository.get_item(chunk.knowledge_item_id)
            page = f", pagina {chunk.page_number}" if chunk.page_number else ""
            typer.echo(
                f"\n{index}. {item.title}{page} — score {result.score:.3f}\n"
                f"Origine: {item.source_uri or '-'}\n"
                f"{chunk.content}"
            )
    except (ValueError, RuntimeError) as error:
        typer.echo(f"Errore ricerca: {error}", err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@app.command()
def summarize(
    path: Annotated[Path, typer.Argument(help="Documento da riassumere.")],
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Summarize a supported local document with Ollama."""

    application = _open_application(database, model, host)
    try:
        typer.echo(_summarize_document(application, path))
    except AIProviderError as error:
        typer.echo(f"Errore Ollama: {error}", err=True)
        raise typer.Exit(code=2) from None
    except (FileNotFoundError, ValueError) as error:
        typer.echo(f"Errore documento: {error}", err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


_SENSITIVE_MEMORY_CATEGORIES = {
    MemoryCategory.IDENTITY,
    MemoryCategory.LOCATION,
    MemoryCategory.RELATIONSHIP,
}


def _parse_memory_category(value: str) -> MemoryCategory:
    try:
        return MemoryCategory(value.strip().lower())
    except ValueError:
        choices = ", ".join(category.value for category in MemoryCategory)
        raise typer.BadParameter(f"Categoria non valida. Valori: {choices}.") from None


def _memory_label(memory: Memory) -> str:
    return f"{memory.category.value}: {memory.value}"


def _consolidate_conversation_memories(
    application: Application,
    conversation: Conversation,
) -> None:
    candidates: list[Memory] = []
    seen: set[tuple[MemoryCategory, str]] = set()

    for message in application.conversations.messages(conversation.id):
        if message.role is not ChatRole.USER:
            continue
        for memory in application.memory.extract(message.content):
            key = (memory.category, memory.value.casefold())
            if key in seen:
                continue
            seen.add(key)
            candidates.append(memory)

    if not candidates:
        return

    automatic = [
        memory
        for memory in candidates
        if memory.category not in _SENSITIVE_MEMORY_CATEGORIES and memory.confidence >= 0.75
    ]
    confirmation_required = [memory for memory in candidates if memory not in automatic]

    stored = len(application.memory.store(automatic, conversation.id))

    for memory in confirmation_required:
        if typer.confirm(f"Memorizzare '{_memory_label(memory)}'?", default=False):
            application.memory.store([memory], conversation.id)
            stored += 1

    if stored:
        typer.echo(f"Memorie consolidate: {stored}.")


@app.command()
def remember(
    text: Annotated[str, typer.Argument(help="Informazione da ricordare.")],
    category: Annotated[
        str,
        typer.Option("--category", "-c", help="Categoria della memoria."),
    ] = MemoryCategory.GENERAL.value,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Store an explicit semantic memory."""

    normalized_text = text.strip()
    if not normalized_text:
        raise typer.BadParameter("La memoria non può essere vuota.")

    application = _open_application(database, settings.ollama_model, settings.ollama_host)
    try:
        memory = Memory(
            category=_parse_memory_category(category),
            value=normalized_text,
            source="manual",
            confidence=1.0,
        )
        memory_id = application.memory.store([memory])[0]
        typer.echo(f"Memoria salvata: {memory_id} — {_memory_label(memory)}")
    finally:
        application.close()


@app.command()
def recall(
    query: Annotated[str, typer.Argument(help="Testo con cui cercare le memorie.")],
    limit: Annotated[int, typer.Option("--limit", "-n", min=1)] = 8,
    minimum_score: Annotated[float, typer.Option("--min-score", min=0.0)] = 1.0,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Recall memories relevant to a query."""

    application = _open_application(database, settings.ollama_model, settings.ollama_host)
    try:
        retriever = MemoryRetriever(limit=limit, minimum_score=minimum_score)
        results = retriever.rank(query, application.memory.all())
        if not results:
            typer.echo("Nessuna memoria rilevante.")
            return

        for index, result in enumerate(results, start=1):
            typer.echo(
                f"{index}. [{result.memory.category.value}] "
                f"{result.memory.value} — score {result.score:.1f}"
            )
    finally:
        application.close()


@app.command()
def memories(
    category: Annotated[str | None, typer.Option("--category", "-c")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """List persisted semantic memories."""

    application = _open_application(database, settings.ollama_model, settings.ollama_host)
    try:
        selected_category = _parse_memory_category(category) if category is not None else None
        records = application.memory.records()
        if selected_category is not None:
            records = [
                record for record in records if record["category"] == selected_category.value
            ]

        if not records:
            typer.echo("Nessuna memoria salvata.")
            return

        for record in records:
            typer.echo(
                f"{record['id']}. [{record['category']}] {record['value']} "
                f"(fonte: {record['source']}, confidenza: {float(record['confidence']):.2f})"
            )
    finally:
        application.close()


@app.command()
def forget(
    memory_id: Annotated[int, typer.Argument(help="ID della memoria da eliminare.", min=1)],
    force: Annotated[bool, typer.Option("--yes", "-y", help="Non chiedere conferma.")] = False,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Delete one semantic memory."""

    application = _open_application(database, settings.ollama_model, settings.ollama_host)
    try:
        if not force and not typer.confirm(f"Eliminare la memoria {memory_id}?", default=False):
            typer.echo("Operazione annullata.")
            return
        application.memory.forget(memory_id)
        typer.echo(f"Memoria {memory_id} eliminata.")
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@app.command()
def profile(
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Show the inspectable profile built from semantic memories."""

    application = _open_application(database, settings.ollama_model, settings.ollama_host)
    try:
        records = application.memory.records()
        if not records:
            typer.echo("Il profilo è vuoto.")
            return

        grouped: dict[str, list[dict[str, object]]] = {}
        for record in records:
            grouped.setdefault(str(record["category"]), []).append(record)

        typer.echo("Profilo ARGO")
        for category_name in sorted(grouped):
            typer.echo(f"\n{category_name.upper()}")
            for record in grouped[category_name]:
                typer.echo(f"- {record['value']} (ID {record['id']})")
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
                answer = _send(
                    application,
                    conversation,
                    content,
                    learn_memories=False,
                )
            except typer.Exit:
                continue
            typer.echo(f"ARGO: {answer}")

        _consolidate_conversation_memories(application, conversation)
    finally:
        application.close()


if __name__ == "__main__":
    app()
