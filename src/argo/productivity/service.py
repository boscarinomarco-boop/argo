from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from argo.productivity.export import write_markdown, write_pdf
from argo.productivity.models import AgendaItem, Note, Task
from argo.productivity.repository import ProductivityRepository


@dataclass(frozen=True, slots=True)
class DailyOverview:
    day: date
    agenda: tuple[AgendaItem, ...]
    due_tasks: tuple[Task, ...]
    open_tasks: tuple[Task, ...]


class ProductivityService:
    """Coordinate daily views and exports without coupling them to the CLI."""

    def __init__(self, repository: ProductivityRepository) -> None:
        self.repository = repository

    def overview(self, day: date) -> DailyOverview:
        open_tasks = self.repository.list_tasks()
        due_tasks = tuple(task for task in open_tasks if task.due_date == day)
        return DailyOverview(
            day=day,
            agenda=tuple(self.repository.list_agenda(day)),
            due_tasks=due_tasks,
            open_tasks=tuple(open_tasks),
        )

    def render_day(self, day: date) -> str:
        overview = self.overview(day)
        lines = [f"# ARGO — {day.isoformat()}", "", "## Agenda"]
        if overview.agenda:
            for item in overview.agenda:
                time_label = (
                    item.start_time.strftime("%H:%M") if item.start_time else "Tutto il giorno"
                )
                if item.end_time:
                    time_label += f"–{item.end_time.strftime('%H:%M')}"
                lines.append(f"- {time_label} — {item.title}")
                if item.details:
                    lines.append(f"  - {item.details}")
        else:
            lines.append("- Nessun appuntamento.")

        lines.extend(["", "## Task in scadenza"])
        if overview.due_tasks:
            for task in overview.due_tasks:
                lines.append(f"- [ ] {task.title} ({task.priority.value})")
        else:
            lines.append("- Nessun task in scadenza.")

        other_tasks = [task for task in overview.open_tasks if task not in overview.due_tasks]
        lines.extend(["", "## Altri task aperti"])
        if other_tasks:
            for task in other_tasks:
                due = f", scadenza {task.due_date.isoformat()}" if task.due_date else ""
                lines.append(f"- [ ] {task.title} ({task.priority.value}{due})")
        else:
            lines.append("- Nessun altro task aperto.")
        return "\n".join(lines) + "\n"

    def export_day(self, day: date, destination: Path, *, pdf: bool = False) -> Path:
        content = self.render_day(day)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if pdf:
            write_pdf(destination, content)
        else:
            write_markdown(destination, content)
        return destination

    def export_all(self, destination: Path, *, pdf: bool = False) -> Path:
        tasks = self.repository.list_tasks(include_completed=True)
        notes = self.repository.list_notes()
        content = _render_archive(tasks, notes)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if pdf:
            write_pdf(destination, content)
        else:
            write_markdown(destination, content)
        return destination


def _render_archive(tasks: list[Task], notes: list[Note]) -> str:
    lines = ["# ARGO — Archivio produttività", "", "## Task"]
    if tasks:
        for task in tasks:
            marker = "x" if task.completed else " "
            due = f" — {task.due_date.isoformat()}" if task.due_date else ""
            lines.append(f"- [{marker}] {task.title} [{task.priority.value}]{due}")
    else:
        lines.append("- Nessun task.")

    lines.extend(["", "## Note"])
    if notes:
        for note in notes:
            lines.extend([f"### {note.title}", "", note.content, ""])
    else:
        lines.append("- Nessuna nota.")
    return "\n".join(lines).rstrip() + "\n"
