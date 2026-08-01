from __future__ import annotations

import sqlite3
from datetime import date, datetime, time

from argo.memory.database import Database
from argo.productivity.models import AgendaItem, Note, Task, TaskPriority


class ProductivityNotFoundError(ValueError):
    """Raised when a requested productivity record does not exist."""


class ProductivityRepository:
    """Persist local tasks, notes and agenda items in ARGO's SQLite database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add_task(
        self,
        title: str,
        *,
        due_date: date | None = None,
        priority: TaskPriority = TaskPriority.NORMAL,
    ) -> Task:
        normalized = _required_text(title, "Task title")
        with self.database.connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks (title, due_date, priority)
                VALUES (?, ?, ?)
                """,
                (normalized, _date_text(due_date), priority.value),
            )
            task_id = cursor.lastrowid
            if task_id is None:
                raise RuntimeError("SQLite did not return a task ID")
            return self._get_task(connection, task_id)

    def list_tasks(
        self,
        *,
        include_completed: bool = False,
        due_date: date | None = None,
    ) -> list[Task]:
        clauses: list[str] = []
        parameters: list[object] = []
        if not include_completed:
            clauses.append("completed = 0")
        if due_date is not None:
            clauses.append("due_date = ?")
            parameters.append(due_date.isoformat())
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self.database.connection() as connection:
            rows = connection.execute(
                f"""
                SELECT * FROM tasks
                {where}
                ORDER BY
                    completed ASC,
                    CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,
                    due_date IS NULL ASC,
                    due_date ASC,
                    id ASC
                """,
                parameters,
            ).fetchall()
        return [_task_from_row(row) for row in rows]

    def complete_task(self, task_id: int) -> Task:
        with self.database.connection() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET completed = 1, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (task_id,),
            )
            if cursor.rowcount == 0:
                raise ProductivityNotFoundError(f"Task {task_id} does not exist")
            return self._get_task(connection, task_id)

    def delete_task(self, task_id: int) -> None:
        self._delete("tasks", task_id, "Task")

    def add_note(self, title: str, content: str) -> Note:
        normalized_title = _required_text(title, "Note title")
        normalized_content = _required_text(content, "Note content")
        with self.database.connection() as connection:
            cursor = connection.execute(
                "INSERT INTO notes (title, content) VALUES (?, ?)",
                (normalized_title, normalized_content),
            )
            note_id = cursor.lastrowid
            if note_id is None:
                raise RuntimeError("SQLite did not return a note ID")
            return self._get_note(connection, note_id)

    def list_notes(self) -> list[Note]:
        with self.database.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM notes ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        return [_note_from_row(row) for row in rows]

    def get_note(self, note_id: int) -> Note:
        with self.database.connection() as connection:
            return self._get_note(connection, note_id)

    def delete_note(self, note_id: int) -> None:
        self._delete("notes", note_id, "Note")

    def add_agenda_item(
        self,
        title: str,
        *,
        event_date: date,
        start_time: time | None = None,
        end_time: time | None = None,
        details: str | None = None,
    ) -> AgendaItem:
        normalized = _required_text(title, "Agenda title")
        if start_time is None and end_time is not None:
            raise ValueError("End time requires a start time")
        if start_time is not None and end_time is not None and end_time <= start_time:
            raise ValueError("End time must be after start time")
        normalized_details = details.strip() if details and details.strip() else None

        with self.database.connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO agenda_items (
                    title, event_date, start_time, end_time, details
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    normalized,
                    event_date.isoformat(),
                    _time_text(start_time),
                    _time_text(end_time),
                    normalized_details,
                ),
            )
            item_id = cursor.lastrowid
            if item_id is None:
                raise RuntimeError("SQLite did not return an agenda item ID")
            return self._get_agenda_item(connection, item_id)

    def list_agenda(self, event_date: date) -> list[AgendaItem]:
        with self.database.connection() as connection:
            rows = connection.execute(
                """
                SELECT * FROM agenda_items
                WHERE event_date = ?
                ORDER BY start_time IS NULL ASC, start_time ASC, id ASC
                """,
                (event_date.isoformat(),),
            ).fetchall()
        return [_agenda_from_row(row) for row in rows]

    def delete_agenda_item(self, item_id: int) -> None:
        self._delete("agenda_items", item_id, "Agenda item")

    @staticmethod
    def _get_task(connection: sqlite3.Connection, task_id: int) -> Task:
        row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            raise ProductivityNotFoundError(f"Task {task_id} does not exist")
        return _task_from_row(row)

    @staticmethod
    def _get_note(connection: sqlite3.Connection, note_id: int) -> Note:
        row = connection.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if row is None:
            raise ProductivityNotFoundError(f"Note {note_id} does not exist")
        return _note_from_row(row)

    @staticmethod
    def _get_agenda_item(connection: sqlite3.Connection, item_id: int) -> AgendaItem:
        row = connection.execute("SELECT * FROM agenda_items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise ProductivityNotFoundError(f"Agenda item {item_id} does not exist")
        return _agenda_from_row(row)

    def _delete(self, table: str, item_id: int, label: str) -> None:
        allowed_tables = {"tasks", "notes", "agenda_items"}
        if table not in allowed_tables:
            raise ValueError("Invalid productivity table")
        with self.database.connection() as connection:
            cursor = connection.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
            if cursor.rowcount == 0:
                raise ProductivityNotFoundError(f"{label} {item_id} does not exist")


def _required_text(value: str, label: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{label} cannot be empty")
    return normalized


def _date_text(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _time_text(value: time | None) -> str | None:
    return value.strftime("%H:%M") if value else None


def _datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _task_from_row(row: sqlite3.Row) -> Task:
    return Task(
        id=int(row["id"]),
        title=str(row["title"]),
        due_date=date.fromisoformat(row["due_date"]) if row["due_date"] else None,
        priority=TaskPriority(str(row["priority"])),
        completed=bool(row["completed"]),
        created_at=datetime.fromisoformat(str(row["created_at"])),
        completed_at=_datetime(row["completed_at"]),
    )


def _note_from_row(row: sqlite3.Row) -> Note:
    return Note(
        id=int(row["id"]),
        title=str(row["title"]),
        content=str(row["content"]),
        created_at=datetime.fromisoformat(str(row["created_at"])),
        updated_at=datetime.fromisoformat(str(row["updated_at"])),
    )


def _agenda_from_row(row: sqlite3.Row) -> AgendaItem:
    return AgendaItem(
        id=int(row["id"]),
        title=str(row["title"]),
        event_date=date.fromisoformat(str(row["event_date"])),
        start_time=time.fromisoformat(row["start_time"]) if row["start_time"] else None,
        end_time=time.fromisoformat(row["end_time"]) if row["end_time"] else None,
        details=str(row["details"]) if row["details"] else None,
        created_at=datetime.fromisoformat(str(row["created_at"])),
    )
