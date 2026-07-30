from __future__ import annotations

from datetime import date, time
from pathlib import Path

import pytest

from argo.memory.database import Database
from argo.productivity.models import TaskPriority
from argo.productivity.repository import (
    ProductivityNotFoundError,
    ProductivityRepository,
)
from argo.productivity.service import ProductivityService


@pytest.fixture
def repository(tmp_path: Path) -> ProductivityRepository:
    database = Database(tmp_path / "argo.db")
    database.initialize()
    return ProductivityRepository(database)


def test_task_lifecycle(repository: ProductivityRepository) -> None:
    task = repository.add_task(
        "  Chiudere il report  ",
        due_date=date(2026, 8, 1),
        priority=TaskPriority.HIGH,
    )

    assert task.title == "Chiudere il report"
    assert repository.list_tasks() == [task]

    completed = repository.complete_task(task.id)

    assert completed.completed is True
    assert completed.completed_at is not None
    assert repository.list_tasks() == []
    assert repository.list_tasks(include_completed=True) == [completed]

    repository.delete_task(task.id)
    assert repository.list_tasks(include_completed=True) == []


def test_task_order_prioritizes_high_priority(repository: ProductivityRepository) -> None:
    repository.add_task("Bassa", priority=TaskPriority.LOW)
    repository.add_task("Alta", priority=TaskPriority.HIGH)
    repository.add_task("Normale", priority=TaskPriority.NORMAL)

    assert [task.title for task in repository.list_tasks()] == ["Alta", "Normale", "Bassa"]


def test_task_can_be_filtered_by_due_date(repository: ProductivityRepository) -> None:
    repository.add_task("Oggi", due_date=date(2026, 8, 1))
    repository.add_task("Domani", due_date=date(2026, 8, 2))

    tasks = repository.list_tasks(due_date=date(2026, 8, 1))

    assert [task.title for task in tasks] == ["Oggi"]


def test_missing_task_raises(repository: ProductivityRepository) -> None:
    with pytest.raises(ProductivityNotFoundError, match="Task 999"):
        repository.complete_task(999)


def test_note_lifecycle(repository: ProductivityRepository) -> None:
    note = repository.add_note("Idea", "Creare un format settimanale")

    assert repository.get_note(note.id) == note
    assert repository.list_notes() == [note]

    repository.delete_note(note.id)

    with pytest.raises(ProductivityNotFoundError, match="Note"):
        repository.get_note(note.id)


def test_agenda_orders_timed_items_before_all_day(repository: ProductivityRepository) -> None:
    day = date(2026, 8, 1)
    repository.add_agenda_item("Promemoria", event_date=day)
    repository.add_agenda_item("Call", event_date=day, start_time=time(10, 30))
    repository.add_agenda_item("Colazione", event_date=day, start_time=time(8, 0))

    assert [item.title for item in repository.list_agenda(day)] == [
        "Colazione",
        "Call",
        "Promemoria",
    ]


def test_agenda_rejects_invalid_time_range(repository: ProductivityRepository) -> None:
    with pytest.raises(ValueError, match="after start"):
        repository.add_agenda_item(
            "Call",
            event_date=date(2026, 8, 1),
            start_time=time(12, 0),
            end_time=time(11, 0),
        )


def test_daily_overview_and_markdown_export(
    repository: ProductivityRepository,
    tmp_path: Path,
) -> None:
    day = date(2026, 8, 1)
    repository.add_task("Inviare preventivo", due_date=day, priority=TaskPriority.HIGH)
    repository.add_agenda_item("Riunione", event_date=day, start_time=time(9, 30))
    service = ProductivityService(repository)

    overview = service.overview(day)
    destination = service.export_day(day, tmp_path / "giornata.md")

    assert [task.title for task in overview.due_tasks] == ["Inviare preventivo"]
    assert [item.title for item in overview.agenda] == ["Riunione"]
    content = destination.read_text(encoding="utf-8")
    assert "# ARGO — 2026-08-01" in content
    assert "09:30 — Riunione" in content
    assert "Inviare preventivo" in content


def test_pdf_export_has_valid_header_and_trailer(
    repository: ProductivityRepository,
    tmp_path: Path,
) -> None:
    repository.add_note("Nota", "Contenuto con caratteri italiani: è già pronto.")
    destination = ProductivityService(repository).export_all(tmp_path / "argo.pdf", pdf=True)
    content = destination.read_bytes()

    assert content.startswith(b"%PDF-1.4")
    assert content.rstrip().endswith(b"%%EOF")
    assert b"/Type /Catalog" in content
