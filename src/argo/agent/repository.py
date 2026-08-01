from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime

from argo.agent.models import AgentPlan, AgentRun, GoalStatus


class AgentRunNotFoundError(LookupError):
    pass


class AgentRunRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.row_factory = sqlite3.Row
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal TEXT NOT NULL,
                status TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                result_json TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self._connection.commit()

    def create(self, plan: AgentPlan) -> AgentRun:
        now = datetime.now(UTC).isoformat()
        plan_json = json.dumps(
            {
                "goal": plan.goal,
                "steps": [
                    {
                        "id": step.id,
                        "description": step.description,
                        "tool_name": step.tool_name,
                        "arguments": step.arguments,
                        "sensitive": step.sensitive,
                    }
                    for step in plan.steps
                ],
            },
            ensure_ascii=False,
        )
        cursor = self._connection.execute(
            """
            INSERT INTO agent_runs(goal, status, plan_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (plan.goal, GoalStatus.PLANNED.value, plan_json, now, now),
        )
        self._connection.commit()
        run_id = cursor.lastrowid
        if run_id is None:
            raise RuntimeError("SQLite did not return an agent run ID")
        return self.get(run_id)

    def update(
        self,
        run_id: int,
        *,
        status: GoalStatus,
        result: object | None = None,
        error: str | None = None,
    ) -> AgentRun:
        result_json = (
            None if result is None else json.dumps(result, ensure_ascii=False, default=str)
        )
        now = datetime.now(UTC).isoformat()
        self._connection.execute(
            """
            UPDATE agent_runs
            SET status = ?, result_json = ?, error = ?, updated_at = ?
            WHERE id = ?
            """,
            (status.value, result_json, error, now, run_id),
        )
        self._connection.commit()
        return self.get(run_id)

    def get(self, run_id: int) -> AgentRun:
        row = self._connection.execute(
            "SELECT * FROM agent_runs WHERE id = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise AgentRunNotFoundError(run_id)
        return _row_to_run(row)

    def list(self, *, limit: int = 20) -> list[AgentRun]:
        rows = self._connection.execute(
            "SELECT * FROM agent_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_row_to_run(row) for row in rows]


def _row_to_run(row: sqlite3.Row) -> AgentRun:
    return AgentRun(
        id=int(row["id"]),
        goal=str(row["goal"]),
        status=GoalStatus(str(row["status"])),
        plan_json=str(row["plan_json"]),
        result_json=None if row["result_json"] is None else str(row["result_json"]),
        error=None if row["error"] is None else str(row["error"]),
        created_at=datetime.fromisoformat(str(row["created_at"])),
        updated_at=datetime.fromisoformat(str(row["updated_at"])),
    )
