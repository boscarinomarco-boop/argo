from __future__ import annotations

from datetime import date, time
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
from argo.productivity.models import TaskPriority
from argo.productivity.repository import ProductivityNotFoundError

task_app = typer.Typer(help="Gestisce i task locali.", no_args_is_help=True)
note_app = typer.Typer(help="Gestisce le note locali.", no_args_is_help=True)
agenda_app = typer.Typer(help="Gestisce l'agenda locale.", no_args_is_help=True)
export_app = typer.Typer(help="Esporta i dati di produttività.", no_args_is_help=True)

app = typer.Typer(
    name="argo",
    help="ARGO Personal AI Operating System.",
    no_args_is_help=True,
)
app.add_typer(task_app, name="task")
app.add_typer(note_app, name="note")
app.add_typer(agenda_app, name="agenda")
app.add_typer(export_app, name="export")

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


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise typer.BadParameter("Usa una data nel formato YYYY-MM-DD.") from None


def _parse_time(value: str | None) -> time | None:
    if value is None:
        return None
    try:
        return time.fromisoformat(value)
    except ValueError:
        raise typer.BadParameter("Usa un orario nel formato HH:MM.") from None


def _parse_priority(value: str) -> TaskPriority:
    try:
        return TaskPriority(value.strip().lower())
    except ValueError:
        raise typer.BadParameter("Priorità non valida: low, normal o high.") from None


def _productivity_application(database: Path) -> Application:
    return _open_application(database, settings.ollama_model, settings.ollama_host)


@task_app.command("add")
def task_add(
    title: Annotated[str, typer.Argument(help="Titolo del task.")],
    due: Annotated[str | None, typer.Option("--due", help="Scadenza YYYY-MM-DD.")] = None,
    priority: Annotated[str, typer.Option("--priority", "-p")] = TaskPriority.NORMAL.value,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Create a local task."""

    application = _productivity_application(database)
    try:
        task = application.productivity.repository.add_task(
            title,
            due_date=_parse_date(due) if due else None,
            priority=_parse_priority(priority),
        )
        typer.echo(f"Task {task.id} creato: {task.title}")
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@task_app.command("list")
def task_list(
    all_tasks: Annotated[bool, typer.Option("--all", help="Include i task completati.")] = False,
    due: Annotated[str | None, typer.Option("--due", help="Filtra per YYYY-MM-DD.")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """List local tasks."""

    application = _productivity_application(database)
    try:
        tasks = application.productivity.repository.list_tasks(
            include_completed=all_tasks,
            due_date=_parse_date(due) if due else None,
        )
        if not tasks:
            typer.echo("Nessun task.")
            return
        for task in tasks:
            marker = "x" if task.completed else " "
            due_label = f" — {task.due_date.isoformat()}" if task.due_date else ""
            typer.echo(f"{task.id}. [{marker}] {task.title} [{task.priority.value}]{due_label}")
    finally:
        application.close()


@task_app.command("done")
def task_done(
    task_id: Annotated[int, typer.Argument(min=1)],
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Mark a task as completed."""

    application = _productivity_application(database)
    try:
        task = application.productivity.repository.complete_task(task_id)
        typer.echo(f"Task {task.id} completato: {task.title}")
    except ProductivityNotFoundError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@task_app.command("remove")
def task_remove(
    task_id: Annotated[int, typer.Argument(min=1)],
    force: Annotated[bool, typer.Option("--yes", "-y")] = False,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Delete a task."""

    if not force and not typer.confirm(f"Eliminare il task {task_id}?", default=False):
        typer.echo("Operazione annullata.")
        return
    application = _productivity_application(database)
    try:
        application.productivity.repository.delete_task(task_id)
        typer.echo(f"Task {task_id} eliminato.")
    except ProductivityNotFoundError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@note_app.command("add")
def note_add(
    title: Annotated[str, typer.Argument(help="Titolo della nota.")],
    content: Annotated[str, typer.Argument(help="Contenuto della nota.")],
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Create a local note."""

    application = _productivity_application(database)
    try:
        note = application.productivity.repository.add_note(title, content)
        typer.echo(f"Nota {note.id} salvata: {note.title}")
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@note_app.command("list")
def note_list(
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """List local notes."""

    application = _productivity_application(database)
    try:
        notes = application.productivity.repository.list_notes()
        if not notes:
            typer.echo("Nessuna nota.")
            return
        for note in notes:
            preview = " ".join(note.content.split())[:80]
            typer.echo(f"{note.id}. {note.title} — {preview}")
    finally:
        application.close()


@note_app.command("show")
def note_show(
    note_id: Annotated[int, typer.Argument(min=1)],
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Show one note."""

    application = _productivity_application(database)
    try:
        note = application.productivity.repository.get_note(note_id)
        typer.echo(f"# {note.title}\n\n{note.content}")
    except ProductivityNotFoundError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@note_app.command("remove")
def note_remove(
    note_id: Annotated[int, typer.Argument(min=1)],
    force: Annotated[bool, typer.Option("--yes", "-y")] = False,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Delete one note."""

    if not force and not typer.confirm(f"Eliminare la nota {note_id}?", default=False):
        typer.echo("Operazione annullata.")
        return
    application = _productivity_application(database)
    try:
        application.productivity.repository.delete_note(note_id)
        typer.echo(f"Nota {note_id} eliminata.")
    except ProductivityNotFoundError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@agenda_app.command("add")
def agenda_add(
    title: Annotated[str, typer.Argument(help="Titolo dell'appuntamento.")],
    day: Annotated[str, typer.Option("--date", help="Data YYYY-MM-DD.")],
    start: Annotated[str | None, typer.Option("--start", help="Ora HH:MM.")] = None,
    end: Annotated[str | None, typer.Option("--end", help="Ora HH:MM.")] = None,
    details: Annotated[str | None, typer.Option("--details")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Add an agenda item."""

    application = _productivity_application(database)
    try:
        item = application.productivity.repository.add_agenda_item(
            title,
            event_date=_parse_date(day),
            start_time=_parse_time(start),
            end_time=_parse_time(end),
            details=details,
        )
        typer.echo(f"Appuntamento {item.id} creato: {item.title}")
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@agenda_app.command("list")
def agenda_list(
    day: Annotated[str | None, typer.Option("--date", help="Data YYYY-MM-DD.")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """List agenda items for one day."""

    application = _productivity_application(database)
    try:
        selected_day = _parse_date(day) if day else date.today()
        items = application.productivity.repository.list_agenda(selected_day)
        if not items:
            typer.echo("Nessun appuntamento.")
            return
        for item in items:
            time_label = item.start_time.strftime("%H:%M") if item.start_time else "Tutto il giorno"
            if item.end_time:
                time_label += f"–{item.end_time.strftime('%H:%M')}"
            typer.echo(f"{item.id}. {time_label} — {item.title}")
    finally:
        application.close()


@agenda_app.command("remove")
def agenda_remove(
    item_id: Annotated[int, typer.Argument(min=1)],
    force: Annotated[bool, typer.Option("--yes", "-y")] = False,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Delete an agenda item."""

    if not force and not typer.confirm(f"Eliminare l'appuntamento {item_id}?", default=False):
        typer.echo("Operazione annullata.")
        return
    application = _productivity_application(database)
    try:
        application.productivity.repository.delete_agenda_item(item_id)
        typer.echo(f"Appuntamento {item_id} eliminato.")
    except ProductivityNotFoundError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@app.command("today")
def today_summary(
    day: Annotated[str | None, typer.Option("--date", help="Data YYYY-MM-DD.")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Show the daily agenda and tasks."""

    application = _productivity_application(database)
    try:
        selected_day = _parse_date(day) if day else date.today()
        typer.echo(application.productivity.render_day(selected_day))
    finally:
        application.close()


@app.command("plan-day")
def plan_day(
    day: Annotated[str | None, typer.Option("--date", help="Data YYYY-MM-DD.")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Print a practical plan for one day."""

    application = _productivity_application(database)
    try:
        selected_day = _parse_date(day) if day else date.today()
        overview = application.productivity.overview(selected_day)
        typer.echo(f"Piano del {overview.day.isoformat()}")
        if overview.agenda:
            typer.echo("\nBlocchi fissi:")
            for item in overview.agenda:
                label = item.start_time.strftime("%H:%M") if item.start_time else "giornata"
                typer.echo(f"- {label}: {item.title}")
        typer.echo("\nPriorità:")
        priorities = list(overview.due_tasks) or list(overview.open_tasks[:3])
        if priorities:
            for index, task in enumerate(priorities[:3], start=1):
                typer.echo(f"{index}. {task.title}")
        else:
            typer.echo("- Nessun task aperto.")
    finally:
        application.close()


@export_app.command("day")
def export_day(
    destination: Annotated[Path, typer.Argument(help="File .md o .pdf di destinazione.")],
    day: Annotated[str | None, typer.Option("--date", help="Data YYYY-MM-DD.")] = None,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Export one daily overview to Markdown or PDF."""

    application = _productivity_application(database)
    try:
        pdf = destination.suffix.lower() == ".pdf"
        if destination.suffix.lower() not in {".md", ".pdf"}:
            raise typer.BadParameter("La destinazione deve terminare con .md o .pdf.")
        selected_day = _parse_date(day) if day else date.today()
        path = application.productivity.export_day(selected_day, destination, pdf=pdf)
        typer.echo(f"Esportato: {path}")
    finally:
        application.close()


@export_app.command("all")
def export_all(
    destination: Annotated[Path, typer.Argument(help="File .md o .pdf di destinazione.")],
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Export tasks and notes to Markdown or PDF."""

    application = _productivity_application(database)
    try:
        pdf = destination.suffix.lower() == ".pdf"
        if destination.suffix.lower() not in {".md", ".pdf"}:
            raise typer.BadParameter("La destinazione deve terminare con .md o .pdf.")
        path = application.productivity.export_all(destination, pdf=pdf)
        typer.echo(f"Esportato: {path}")
    finally:
        application.close()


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
