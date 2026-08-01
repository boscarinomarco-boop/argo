from __future__ import annotations

import os
import subprocess
import sys
import time as time_module
from datetime import date, time
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Annotated

import typer

from argo.ai.models import ChatMessage, ChatRequest, ChatRole
from argo.ai.provider import AIProviderError
from argo.application import Application, create_application
from argo.config import SETTINGS_PATH, ensure_settings_file, settings
from argo.conversation.models import Conversation
from argo.conversation.repository import ConversationNotFoundError, ConversationRepository
from argo.daemon.client import DaemonClient, DaemonClientError
from argo.daemon.config import DaemonConfig
from argo.memory.models import Memory, MemoryCategory
from argo.memory.retrieval import MemoryRetriever
from argo.productivity.models import TaskPriority
from argo.productivity.repository import ProductivityNotFoundError
from argo.voice.backends import (
    FallbackSpeaker,
    FFmpegRecorder,
    FFmpegVADRecorder,
    MacOSSpeaker,
    Qwen3TTSSpeaker,
    WhisperCppTranscriber,
)
from argo.voice.contracts import Speaker
from argo.voice.errors import VoiceError
from argo.voice.service import VoiceService
from argo.voice.session import VoiceConversationSession
from argo.voice.streaming import (
    KeyboardBargeIn,
    SentenceSegmenter,
    SpeechQueue,
    SpeechQueueError,
    VoiceBargeInController,
)
from argo.voice.timings import VoiceTurnTimings
from argo.voice.wakeword import WakeWordGate


def _format_ollama_ns_metric(metrics: dict[str, object], key: str) -> str:
    value = metrics.get(key)
    if not isinstance(value, (int, float)):
        return "n/d"
    return f"{float(value) / 1_000_000_000:.3f}s"


def _resolve_whisper_model(preferred: str) -> tuple[Path, bool]:
    model_directory = Path.home() / ".local/share/argo/models"
    preferred_name = preferred.strip().lower() or "small"
    preferred_path = model_directory / f"ggml-{preferred_name}.bin"
    if preferred_path.exists():
        return preferred_path, False

    for fallback_name in ("small", "base", "tiny"):
        fallback_path = model_directory / f"ggml-{fallback_name}.bin"
        if fallback_path.exists():
            return fallback_path, fallback_name != preferred_name
    return preferred_path, False


def _build_voice_speaker(
    backend: str,
    *,
    tts_voice: str | None,
    tts_rate: int | None,
    qwen_executable: str,
    qwen_model_path: Path,
    qwen_server_port: int,
    qwen_speaker: str,
    qwen_language: str,
    qwen_instruct: str,
    fallback_to_say: bool,
) -> Speaker:
    normalized = backend.strip().lower()
    say_speaker = MacOSSpeaker(voice=tts_voice, rate=tts_rate)
    if normalized == "say":
        return say_speaker
    if normalized not in {"auto", "qwen3tts", "qwen"}:
        raise typer.BadParameter("tts_backend deve essere uno tra: auto, qwen3tts, say")

    qwen_speaker_backend = Qwen3TTSSpeaker(
        model_path=qwen_model_path,
        executable=qwen_executable,
        speaker=qwen_speaker,
        language=qwen_language,
        server_port=qwen_server_port,
        instruct=qwen_instruct or None,
    )
    if normalized == "auto" or fallback_to_say:
        return FallbackSpeaker(primary=qwen_speaker_backend, fallback=say_speaker)
    return qwen_speaker_backend


task_app = typer.Typer(help="Gestisce i task locali.", no_args_is_help=True)
note_app = typer.Typer(help="Gestisce le note locali.", no_args_is_help=True)
agenda_app = typer.Typer(help="Gestisce l'agenda locale.", no_args_is_help=True)
export_app = typer.Typer(help="Esporta i dati di produttività.", no_args_is_help=True)
goal_app = typer.Typer(help="Pianifica ed esegue obiettivi multi-step.", no_args_is_help=True)
daemon_app = typer.Typer(help="Gestisce il processo ARGO residente.", no_args_is_help=True)
settings_app = typer.Typer(help="Gestisce la configurazione locale.", no_args_is_help=True)

app = typer.Typer(
    name="argo",
    help="ARGO Personal AI Operating System.",
    no_args_is_help=True,
)
app.add_typer(task_app, name="task")
app.add_typer(note_app, name="note")
app.add_typer(agenda_app, name="agenda")
app.add_typer(export_app, name="export")
app.add_typer(goal_app, name="goal")
app.add_typer(daemon_app, name="daemon")
app.add_typer(settings_app, name="settings")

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


@goal_app.command("plan")
def goal_plan(
    goal: Annotated[str, typer.Argument(help="Obiettivo da decomporre.")],
    max_steps: Annotated[int, typer.Option("--max-steps", min=1, max=12)] = 6,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Create and print an agent plan without executing it."""

    application = _open_application(database, model, host)
    try:
        plan = application.agent.plan(goal, max_steps=max_steps)
        typer.echo(f"Obiettivo: {plan.goal}")
        for index, step in enumerate(plan.steps, start=1):
            tool = f" [{step.tool_name}]" if step.tool_name else ""
            approval = " [approvazione]" if step.sensitive else ""
            typer.echo(f"{index}. {step.description}{tool}{approval}")
    except Exception as error:
        typer.echo(f"Impossibile creare il piano: {error}", err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@goal_app.command("run")
def goal_run(
    goal: Annotated[str, typer.Argument(help="Obiettivo da eseguire.")],
    max_steps: Annotated[int, typer.Option("--max-steps", min=1, max=12)] = 6,
    approve: Annotated[bool, typer.Option("--approve", help="Approva gli step sensibili.")] = False,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Plan and execute an agent goal."""

    application = _open_application(database, model, host)
    try:
        plan = application.agent.plan(goal, max_steps=max_steps)
        typer.echo(f"Piano creato: {len(plan.steps)} step")
        result = application.agent.execute(plan, approved=approve)
        typer.echo(f"Esecuzione {result.run_id}: {result.status.value}")
        for step_id, output in result.outputs.items():
            typer.echo(f"- {step_id}: {output}")
    except Exception as error:
        typer.echo(f"Esecuzione fallita: {error}", err=True)
        raise typer.Exit(code=1) from None
    finally:
        application.close()


@goal_app.command("history")
def goal_history(
    limit: Annotated[int, typer.Option("--limit", min=1, max=100)] = 20,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Show recent agent executions."""

    application = _productivity_application(database)
    try:
        runs = application.agent.history(limit=limit)
        if not runs:
            typer.echo("Nessuna esecuzione agentica.")
            return
        for run in runs:
            typer.echo(f"{run.id}. [{run.status.value}] {run.goal}")
            if run.error:
                typer.echo(f"   errore: {run.error}")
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
            confidence_value = record["confidence"]
            if not isinstance(confidence_value, (int, float, str)):
                raise TypeError("Memory confidence must be numeric")
            confidence = float(confidence_value)
            typer.echo(
                f"{record['id']}. [{record['category']}] {record['value']} "
                f"(fonte: {record['source']}, confidenza: {confidence:.2f})"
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


@app.command()
def voice(
    model_path: Annotated[
        Path | None,
        typer.Option("--whisper-model", help="Percorso del modello whisper.cpp GGML."),
    ] = None,
    whisper_executable: Annotated[str, typer.Option("--whisper-bin")] = "whisper-cli",
    input_device: Annotated[str, typer.Option("--input-device")] = settings.voice_input_device,
    language: Annotated[str, typer.Option("--language", "-l")] = settings.voice_language,
    whisper_model: Annotated[
        str,
        typer.Option("--whisper-model-name", help="Modello Whisper: tiny, base, small, medium..."),
    ] = settings.voice_whisper_model,
    whisper_prompt: Annotated[
        str,
        typer.Option("--whisper-prompt", help="Contesto iniziale passato a whisper.cpp."),
    ] = settings.voice_whisper_prompt,
    tts_backend: Annotated[
        str,
        typer.Option("--tts-backend", help="Backend TTS: auto, qwen3tts oppure say."),
    ] = settings.voice_tts_backend,
    tts_voice: Annotated[str | None, typer.Option("--voice")] = None,
    tts_rate: Annotated[int | None, typer.Option("--rate", min=80, max=500)] = None,
    tts_executable: Annotated[str, typer.Option("--tts-bin")] = settings.voice_tts_executable,
    tts_model_path: Annotated[Path, typer.Option("--tts-model")] = settings.voice_tts_model_path,
    tts_server_port: Annotated[
        int, typer.Option("--tts-port", min=1024, max=65535)
    ] = settings.voice_tts_server_port,
    tts_speaker: Annotated[str, typer.Option("--tts-speaker")] = settings.voice_tts_speaker,
    tts_language: Annotated[str, typer.Option("--tts-language")] = settings.voice_tts_language,
    tts_instruct: Annotated[str, typer.Option("--tts-instruct")] = settings.voice_tts_instruct,
    text: Annotated[
        str | None,
        typer.Option("--text", help="Salta il microfono e usa questo testo."),
    ] = None,
    once: Annotated[bool, typer.Option("--once", help="Esegue un solo turno.")] = False,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
    use_daemon: Annotated[bool, typer.Option("--daemon", help="Usa il daemon locale.")] = False,
    daemon_port: Annotated[int, typer.Option("--daemon-port")] = 8765,
    hands_free: Annotated[
        bool,
        typer.Option(
            "--hands-free",
            help="Termina automaticamente la registrazione dopo il silenzio.",
        ),
    ] = False,
    silence_duration: Annotated[
        float,
        typer.Option("--silence-duration", min=0.3, max=5.0),
    ] = settings.voice_silence_duration,
    max_utterance: Annotated[
        float,
        typer.Option("--max-utterance", min=2.0, max=120.0),
    ] = settings.voice_max_utterance,
    show_timings: Annotated[
        bool,
        typer.Option("--timings/--no-timings", help="Mostra i tempi di ogni fase vocale."),
    ] = True,
    interruptible: Annotated[
        bool,
        typer.Option(
            "--interruptible/--no-interruptible",
            help="Permette di interrompere la voce di ARGO premendo Invio.",
        ),
    ] = settings.voice_interruptible,
    voice_barge_in: Annotated[
        bool,
        typer.Option(
            "--voice-barge-in/--no-voice-barge-in",
            help="Interrompe ARGO quando rileva la tua voce (sperimentale; consigliate cuffie).",
        ),
    ] = settings.voice_barge_in,
    barge_in_threshold_db: Annotated[
        int,
        typer.Option("--barge-in-threshold-db", min=-80, max=0),
    ] = settings.voice_barge_in_threshold_db,
    barge_in_min_speech: Annotated[
        float,
        typer.Option("--barge-in-min-speech", min=0.1, max=2.0),
    ] = settings.voice_barge_in_min_speech,
    barge_in_grace_period: Annotated[
        float,
        typer.Option("--barge-in-grace-period", min=0.0, max=5.0),
    ] = settings.voice_barge_in_grace_period,
    always_on: Annotated[
        bool,
        typer.Option(
            "--always-on/--no-always-on",
            help="Resta in standby e si attiva solo dopo la wake word.",
        ),
    ] = settings.voice_always_on,
    wake_word: Annotated[
        str,
        typer.Option("--wake-word", help="Parola o frase che attiva ARGO."),
    ] = settings.voice_wake_word,
    wake_acknowledgement: Annotated[
        bool,
        typer.Option(
            "--wake-ack/--no-wake-ack",
            help="Conferma vocalmente quando ARGO sente solo la wake word.",
        ),
    ] = settings.voice_wake_acknowledgement,
    conversation_session: Annotated[
        bool,
        typer.Option(
            "--conversation-session/--no-conversation-session",
            help="Mantiene attiva una breve sessione dopo la wake word.",
        ),
    ] = settings.voice_conversation_session,
    conversation_timeout: Annotated[
        float,
        typer.Option("--conversation-timeout", min=1.0, max=300.0),
    ] = settings.voice_conversation_timeout,
    conversation_max_followups: Annotated[
        int,
        typer.Option("--conversation-max-followups", min=0, max=100),
    ] = settings.voice_conversation_max_followups,
) -> None:
    """Start a low-latency voice conversation with streamed LLM and speech."""

    if model_path is None:
        model_path, used_fallback_model = _resolve_whisper_model(whisper_model)
        if used_fallback_model:
            typer.echo(f"[STT] {whisper_model} non trovato; uso temporaneamente {model_path.name}.")

    speaker_backend = _build_voice_speaker(
        tts_backend,
        tts_voice=tts_voice,
        tts_rate=tts_rate,
        qwen_executable=tts_executable,
        qwen_model_path=tts_model_path,
        qwen_server_port=tts_server_port,
        qwen_speaker=tts_speaker,
        qwen_language=tts_language,
        qwen_instruct=tts_instruct,
        fallback_to_say=settings.voice_tts_fallback_to_say,
    )

    application = None if use_daemon else _open_application(database, model, host)
    effective_hands_free = hands_free or always_on
    voice_service = VoiceService(
        recorder=(
            FFmpegVADRecorder(
                input_device=input_device,
                silence_duration=silence_duration,
                max_duration=max_utterance,
            )
            if effective_hands_free
            else FFmpegRecorder(input_device=input_device)
        ),
        transcriber=WhisperCppTranscriber(
            model_path=model_path,
            executable=whisper_executable,
            language=language,
            initial_prompt=whisper_prompt or None,
        ),
        speaker=speaker_backend,
    )
    voice_service.start()
    if isinstance(speaker_backend, FallbackSpeaker) and speaker_backend.using_fallback:
        typer.echo("[TTS] Qwen3-TTS non disponibile: uso macOS say come fallback.")
    elif tts_backend.strip().lower() != "say":
        typer.echo(f"[TTS] Qwen3-TTS attivo — voce {tts_speaker}, lingua {tts_language}.")
    wake_gate = WakeWordGate(wake_word) if always_on else None
    conversation = VoiceConversationSession(
        timeout_seconds=conversation_timeout,
        max_followup_turns=conversation_max_followups,
        end_phrases=settings.voice_conversation_end_phrases,
    )
    voice_instruction = (
        "Modalità vocale: rispondi in italiano in modo naturale e conciso. "
        "Preferisci da una a tre frasi brevi. Evita markdown, tabelle ed elenchi "
        "salvo richiesta esplicita dell'utente."
    )

    try:
        conversation_id: int | None = None
        if application is not None:
            conversation_id = application.conversations.create_conversation(
                title="Voice session"
            ).id
        daemon_client = DaemonClient(port=daemon_port)
        typer.echo("ARGO Voice streaming — premi Ctrl+C per uscire.")
        if interruptible:
            typer.echo("Durante la risposta di ARGO, premi Invio per interromperlo e parlare.")
        if voice_barge_in:
            typer.echo(
                "Barge-in vocale attivo (sperimentale): parla per interrompere ARGO. "
                "Funziona meglio con cuffie o poco ritorno audio nel microfono."
            )
        if always_on:
            typer.echo(f'Modalità always-on attiva — pronuncia "{wake_word}" per attivare ARGO.')
            if conversation_session:
                typer.echo(
                    "Sessione conversazionale attiva: dopo la wake word puoi continuare "
                    f"senza ripeterla per {conversation_max_followups} follow-up "
                    f"o {conversation_timeout:.0f}s di inattività."
                )
        pending_text = text

        while True:
            try:
                recording_seconds = 0.0
                transcription_seconds = 0.0
                used_pending_text = pending_text is not None
                if used_pending_text:
                    assert pending_text is not None
                    user_text = pending_text.strip()
                    pending_text = None
                else:
                    with TemporaryDirectory(prefix="argo-voice-") as directory:
                        audio_path = Path(directory) / "input.wav"
                        if effective_hands_free:
                            typer.echo("Parla ora; termino automaticamente dopo il silenzio...")
                        else:
                            input("Premi Invio per parlare... ")
                        listen_result = voice_service.listen_with_timings(audio_path)
                        user_text = listen_result.text
                        recording_seconds = listen_result.recording_seconds
                        transcription_seconds = listen_result.transcription_seconds
                        if show_timings:
                            typer.echo(
                                "[tempi] input "
                                f"{listen_result.timings.total_seconds:.2f}s "
                                f"(registrazione {listen_result.recording_seconds:.2f}s — "
                                f"trascrizione {listen_result.transcription_seconds:.2f}s)"
                            )

                if not user_text:
                    continue

                if wake_gate is not None and not used_pending_text:
                    wake_match = wake_gate.match(user_text)
                    if wake_match.matched:
                        if conversation_session:
                            conversation.open()
                        if wake_match.command:
                            user_text = wake_match.command
                            typer.echo(f'[wake] "{wake_word}" rilevata')
                        else:
                            typer.echo(f'[wake] "{wake_word}" rilevata — ti ascolto...')
                            if wake_acknowledgement:
                                voice_service.speak("Sì?")
                            with TemporaryDirectory(prefix="argo-wake-") as directory:
                                audio_path = Path(directory) / "command.wav"
                                listen_result = voice_service.listen_with_timings(audio_path)
                                user_text = listen_result.text.strip()
                                recording_seconds += listen_result.recording_seconds
                                transcription_seconds += listen_result.transcription_seconds
                            if not user_text:
                                continue
                    elif conversation_session and conversation.active:
                        decision = conversation.accept_followup(user_text)
                        if decision.ended:
                            typer.echo("[sessione] chiusa — ritorno in standby")
                            continue
                        if decision.accepted:
                            typer.echo(
                                "[sessione] follow-up accettato senza wake word "
                                f"({conversation.remaining_followups} rimanenti)"
                            )
                        else:
                            if show_timings:
                                typer.echo("[wake] sessione scaduta — wake word richiesta")
                            continue
                    else:
                        if show_timings:
                            typer.echo("[wake] ignorato — wake word non rilevata")
                        continue

                typer.echo(f"Tu: {user_text}")
                response_started = perf_counter()
                first_token_at: float | None = None
                first_sentence_at: float | None = None
                segmenter = SentenceSegmenter()
                voice_barge_controller = VoiceBargeInController(
                    input_device=input_device,
                    enabled=voice_barge_in,
                    threshold_db=barge_in_threshold_db,
                    min_speech_seconds=barge_in_min_speech,
                    grace_period_seconds=barge_in_grace_period,
                )
                speech_queue = SpeechQueue(
                    voice_service.speak,
                    stop_speaking=voice_service.stop_speaking,
                    on_first_start=(voice_barge_controller.start if voice_barge_in else None),
                )
                voice_barge_controller.bind(speech_queue)
                speech_queue.start()
                barge_in = KeyboardBargeIn(speech_queue.cancel) if interruptible else None
                if barge_in is not None:
                    barge_in.start()
                typer.echo("ARGO: ", nl=False)
                ollama_metrics: dict[str, object] = {}

                try:
                    if use_daemon:
                        stream = daemon_client.chat_stream(
                            user_text,
                            conversation_id,
                            response_instruction=voice_instruction,
                        )
                        for event in stream:
                            event_type = event.get("type")
                            if event_type == "start":
                                conversation_id = int(event["conversation_id"])
                                continue
                            if event_type == "metrics":
                                raw_metrics = event.get("metrics", {})
                                if isinstance(raw_metrics, dict):
                                    ollama_metrics = raw_metrics
                                continue
                            if event_type != "chunk":
                                continue
                            chunk = str(event.get("content", ""))
                            if not chunk:
                                continue
                            now = perf_counter()
                            if first_token_at is None:
                                first_token_at = now
                            typer.echo(chunk, nl=False)
                            for sentence in segmenter.feed(chunk):
                                if first_sentence_at is None:
                                    first_sentence_at = perf_counter()
                                speech_queue.enqueue(sentence)
                    else:
                        assert application is not None
                        assert conversation_id is not None
                        for chunk in application.chat.stream_message(
                            conversation_id,
                            user_text,
                            response_instruction=voice_instruction,
                        ):
                            now = perf_counter()
                            if first_token_at is None:
                                first_token_at = now
                            typer.echo(chunk, nl=False)
                            for sentence in segmenter.feed(chunk):
                                if first_sentence_at is None:
                                    first_sentence_at = perf_counter()
                                speech_queue.enqueue(sentence)

                    final_segment = segmenter.flush()
                    if final_segment is not None:
                        if first_sentence_at is None:
                            first_sentence_at = perf_counter()
                        speech_queue.enqueue(final_segment)
                    llm_completed_at = perf_counter()
                    typer.echo()
                    speech_queue.wait()
                    speech_completed_at = perf_counter()
                    first_audio_at = speech_queue.first_started_at
                finally:
                    if barge_in is not None:
                        barge_in.close()
                    voice_barge_controller.close()
                    speech_queue.close()

                if speech_queue.cancelled:
                    typer.echo("[voce] risposta interrotta — ascolto riattivato.")

                if conversation_session and conversation.active:
                    conversation.touch()

                if show_timings:
                    llm_first_token_seconds = (
                        None if first_token_at is None else first_token_at - response_started
                    )
                    llm_first_sentence_seconds = (
                        None if first_sentence_at is None else first_sentence_at - response_started
                    )
                    first_audio_seconds = (
                        None if first_audio_at is None else first_audio_at - response_started
                    )
                    speech_duration_seconds = (
                        0.0 if first_audio_at is None else speech_completed_at - first_audio_at
                    )
                    turn_timings = VoiceTurnTimings(
                        recording_seconds=recording_seconds,
                        transcription_seconds=transcription_seconds,
                        llm_first_token_seconds=llm_first_token_seconds,
                        llm_first_sentence_seconds=llm_first_sentence_seconds,
                        first_audio_seconds=first_audio_seconds,
                        llm_total_seconds=llm_completed_at - response_started,
                        speech_duration_seconds=speech_duration_seconds,
                        post_input_seconds=speech_completed_at - response_started,
                    )

                    def _format_optional(value: float | None) -> str:
                        return "n/d" if value is None else f"{value:.2f}s"

                    typer.echo(
                        "[tempi] first token "
                        f"{_format_optional(turn_timings.llm_first_token_seconds)} — "
                        "prima frase "
                        f"{_format_optional(turn_timings.llm_first_sentence_seconds)} — "
                        "primo audio "
                        f"{_format_optional(turn_timings.first_audio_seconds)}"
                    )
                    typer.echo(
                        f"[tempi] LLM totale {turn_timings.llm_total_seconds:.2f}s — "
                        f"voce {turn_timings.speech_duration_seconds:.2f}s — "
                        f"totale {turn_timings.total_seconds:.2f}s"
                    )
                    if ollama_metrics:
                        prepare = ollama_metrics.get("prepare_seconds")
                        prepare_label = (
                            f"{float(prepare):.3f}s" if isinstance(prepare, (int, float)) else "n/d"
                        )
                        load_label = _format_ollama_ns_metric(ollama_metrics, "load_duration")
                        prompt_eval_label = _format_ollama_ns_metric(
                            ollama_metrics, "prompt_eval_duration"
                        )
                        eval_label = _format_ollama_ns_metric(ollama_metrics, "eval_duration")
                        typer.echo(
                            "[ollama] prepare "
                            f"{prepare_label} — load {load_label} — "
                            f"prompt eval {prompt_eval_label} — eval {eval_label}"
                        )
                        typer.echo(
                            "[prompt] "
                            f"{ollama_metrics.get('prompt_messages', 'n/d')} messaggi — "
                            f"{ollama_metrics.get('prompt_characters', 'n/d')} caratteri — "
                            f"memorie {ollama_metrics.get('retrieved_memories', 'n/d')} — "
                            f"knowledge {ollama_metrics.get('retrieved_knowledge', 'n/d')}"
                        )
                        typer.echo(
                            "[context] knowledge "
                            f"{ollama_metrics.get('knowledge_policy', 'n/d')} — "
                            f"{ollama_metrics.get('knowledge_characters', 'n/d')} caratteri — "
                            f"soglia {ollama_metrics.get('knowledge_effective_threshold', 'n/d')}"
                        )

                if once or text is not None:
                    break
            except (
                AIProviderError,
                VoiceError,
                DaemonClientError,
                SpeechQueueError,
            ) as error:
                typer.echo(f"Errore voce: {error}", err=True)
                raise typer.Exit(code=1) from None
            except (EOFError, KeyboardInterrupt):
                typer.echo("\nSessione vocale terminata.")
                break
    finally:
        voice_service.close()
        if application is not None:
            application.close()


@daemon_app.command("run", hidden=True)
def daemon_run(
    daemon_host: Annotated[str, typer.Option("--daemon-host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8765,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Run the local daemon in the foreground."""

    from argo.daemon.server import ArgoHTTPServer, DaemonService

    application = _open_application(database, model, host)
    server = ArgoHTTPServer((daemon_host, port), DaemonService(application))
    typer.echo(f"ARGO daemon in ascolto su http://{daemon_host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        typer.echo("\nDaemon arrestato.")
    finally:
        server.server_close()
        application.close()


@daemon_app.command("start")
def daemon_start(
    daemon_host: Annotated[str, typer.Option("--daemon-host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8765,
    model: Annotated[str, typer.Option("--model", "-m")] = settings.ollama_model,
    host: Annotated[str, typer.Option("--host")] = settings.ollama_host,
    database: Annotated[Path, typer.Option("--database", "-d")] = settings.database_path,
) -> None:
    """Start ARGO as a detached local process."""

    config = DaemonConfig(host=daemon_host, port=port)
    config.runtime_dir.mkdir(parents=True, exist_ok=True)
    client = DaemonClient(host=daemon_host, port=port, timeout=2.0)
    try:
        client.health()
    except DaemonClientError:
        pass
    else:
        typer.echo(f"Il daemon è già attivo su {daemon_host}:{port}.")
        return

    command = [
        sys.executable,
        "-m",
        "argo.daemon.runner",
        "--host",
        daemon_host,
        "--port",
        str(port),
        "--database",
        str(database),
        "--model",
        model,
        "--ollama-host",
        host,
    ]
    with config.log_path.open("ab") as log_file:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=os.environ.copy(),
        )
    config.pid_path.write_text(str(process.pid), encoding="utf-8")
    for _ in range(30):
        time_module.sleep(0.1)
        try:
            client.health()
        except DaemonClientError:
            continue
        typer.echo(f"Daemon ARGO avviato (PID {process.pid}) su {daemon_host}:{port}.")
        return
    typer.echo(f"Il daemon non ha risposto. Controlla {config.log_path}", err=True)
    raise typer.Exit(code=1)


@settings_app.command("path")
def settings_path() -> None:
    """Show the settings file used by ARGO."""

    typer.echo(str(ensure_settings_file()))


@settings_app.command("show")
def settings_show() -> None:
    """Show the effective settings loaded by ARGO."""

    typer.echo(f"File: {SETTINGS_PATH}")
    typer.echo(f"Voice input device: {settings.voice_input_device}")
    typer.echo(f"Voice silence duration: {settings.voice_silence_duration}")
    typer.echo(f"Voice max utterance: {settings.voice_max_utterance}")
    typer.echo(f"Voice language: {settings.voice_language}")
    typer.echo(f"Whisper model: {settings.voice_whisper_model}")
    typer.echo(f"Whisper prompt: {settings.voice_whisper_prompt}")
    typer.echo(f"TTS backend: {settings.voice_tts_backend}")
    typer.echo(f"TTS executable: {settings.voice_tts_executable}")
    typer.echo(f"TTS model path: {settings.voice_tts_model_path}")
    typer.echo(f"TTS server port: {settings.voice_tts_server_port}")
    typer.echo(f"TTS speaker: {settings.voice_tts_speaker}")
    typer.echo(f"TTS language: {settings.voice_tts_language}")
    typer.echo(f"TTS instruct: {settings.voice_tts_instruct or '(none)'}")
    typer.echo(f"TTS fallback to say: {settings.voice_tts_fallback_to_say}")
    typer.echo(f"Voice interruptible: {settings.voice_interruptible}")
    typer.echo(f"Voice barge-in: {settings.voice_barge_in}")
    typer.echo(f"Barge-in threshold dB: {settings.voice_barge_in_threshold_db}")
    typer.echo(f"Barge-in min speech: {settings.voice_barge_in_min_speech}")
    typer.echo(f"Barge-in grace period: {settings.voice_barge_in_grace_period}")
    typer.echo(f"Voice always-on: {settings.voice_always_on}")
    typer.echo(f"Wake word: {settings.voice_wake_word}")
    typer.echo(f"Wake acknowledgement: {settings.voice_wake_acknowledgement}")
    typer.echo(f"Conversation session: {settings.voice_conversation_session}")
    typer.echo(f"Conversation timeout: {settings.voice_conversation_timeout}")
    typer.echo(f"Conversation max follow-ups: {settings.voice_conversation_max_followups}")
    typer.echo("Conversation end phrases: " + ", ".join(settings.voice_conversation_end_phrases))
    typer.echo(f"Ollama host: {settings.ollama_host}")
    typer.echo(f"Ollama model: {settings.ollama_model}")
    typer.echo(f"Ollama keep alive: {settings.ollama_keep_alive}")
    typer.echo(f"Ollama warmup: {settings.ollama_warmup}")
    typer.echo(f"Prompt history messages: {settings.prompt_max_history_messages}")
    typer.echo(f"Prompt memories: {settings.prompt_max_memories}")
    typer.echo(f"Prompt documents: {settings.prompt_max_documents}")
    typer.echo(f"Knowledge minimum score: {settings.prompt_knowledge_minimum_score}")
    typer.echo(f"Knowledge score window: {settings.prompt_knowledge_score_window}")
    typer.echo(f"Knowledge max characters: {settings.prompt_knowledge_max_characters}")
    typer.echo(f"Knowledge skip conversational: {settings.prompt_knowledge_skip_conversational}")
    typer.echo(f"Database: {settings.database_path}")


@daemon_app.command("status")
def daemon_status(
    daemon_host: Annotated[str, typer.Option("--daemon-host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8765,
) -> None:
    """Show daemon health and runtime information."""

    try:
        health = DaemonClient(host=daemon_host, port=port, timeout=3.0).health()
    except DaemonClientError as error:
        typer.echo(f"Daemon non attivo: {error}", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Daemon: {health['status']}")
    typer.echo(f"Modello: {health['model']}")
    typer.echo(f"Database: {health['database']}")
    typer.echo(f"Ollama: {health['ollama_status']}")
    typer.echo(f"Keep alive: {health.get('keep_alive', 'n/d')}")
    typer.echo(f"Warm-up: {'eseguito' if health.get('warmup') else 'nessun dato'}")


@daemon_app.command("stop")
def daemon_stop(
    daemon_host: Annotated[str, typer.Option("--daemon-host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8765,
) -> None:
    """Stop the running local daemon."""

    config = DaemonConfig(host=daemon_host, port=port)
    try:
        DaemonClient(host=daemon_host, port=port, timeout=5.0).shutdown()
    except DaemonClientError as error:
        typer.echo(f"Daemon non attivo: {error}", err=True)
        raise typer.Exit(code=1) from None
    config.pid_path.unlink(missing_ok=True)
    typer.echo("Arresto del daemon richiesto.")


if __name__ == "__main__":
    app()
