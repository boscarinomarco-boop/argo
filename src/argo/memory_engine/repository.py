from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from argo.memory.database import Database
from argo.memory_engine.models import MemoryKind, MemoryRecord


class CognitiveMemoryRepository:
    def __init__(self, database: Database) -> None:
        self._database = database
        self.initialize()

    def initialize(self) -> None:
        with self._database.connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS cognitive_memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    normalized_content TEXT NOT NULL,
                    importance REAL NOT NULL,
                    confidence REAL NOT NULL,
                    source TEXT NOT NULL,
                    conversation_id TEXT NOT NULL DEFAULT '',
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(kind, normalized_content, conversation_id)
                );
                CREATE INDEX IF NOT EXISTS idx_cognitive_memories_kind
                    ON cognitive_memories(kind);
                CREATE INDEX IF NOT EXISTS idx_cognitive_memories_conversation
                    ON cognitive_memories(conversation_id);
                """
            )

    def upsert(self, memory: MemoryRecord) -> MemoryRecord:
        normalized = self._normalize(memory.content)
        with self._database.connection() as connection:
            connection.execute(
                """
                INSERT INTO cognitive_memories (
                    kind, content, normalized_content, importance, confidence,
                    source, conversation_id, metadata_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(kind, normalized_content, conversation_id)
                DO UPDATE SET
                    content = excluded.content,
                    importance = MAX(importance, excluded.importance),
                    confidence = MAX(confidence, excluded.confidence),
                    source = excluded.source,
                    metadata_json = excluded.metadata_json,
                    updated_at = excluded.updated_at
                """,
                (
                    memory.kind.value,
                    memory.content.strip(),
                    normalized,
                    memory.importance,
                    memory.confidence,
                    memory.source,
                    memory.conversation_id or "",
                    json.dumps(memory.metadata, ensure_ascii=False, sort_keys=True),
                    memory.created_at.isoformat(),
                    memory.updated_at.isoformat(),
                ),
            )
            row = connection.execute(
                """
                SELECT * FROM cognitive_memories
                WHERE kind = ? AND normalized_content = ?
                  AND conversation_id IS ?
                """,
                (memory.kind.value, normalized, memory.conversation_id or ""),
            ).fetchone()
        if row is None:
            raise RuntimeError("memory was not persisted")
        return self._from_row(row)

    def list(self, kinds: tuple[MemoryKind, ...] = ()) -> list[MemoryRecord]:
        sql = "SELECT * FROM cognitive_memories"
        parameters: list[str] = []
        if kinds:
            placeholders = ", ".join("?" for _ in kinds)
            sql += f" WHERE kind IN ({placeholders})"
            parameters.extend(kind.value for kind in kinds)
        sql += " ORDER BY importance DESC, updated_at DESC, id DESC"
        with self._database.connection() as connection:
            rows = connection.execute(sql, parameters).fetchall()
        return [self._from_row(row) for row in rows]

    def delete(self, memory_id: int) -> bool:
        with self._database.connection() as connection:
            cursor = connection.execute("DELETE FROM cognitive_memories WHERE id = ?", (memory_id,))
            return cursor.rowcount > 0

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(value.casefold().split())

    @staticmethod
    def _from_row(row: sqlite3.Row) -> MemoryRecord:
        return MemoryRecord(
            id=int(row["id"]),
            kind=MemoryKind(row["kind"]),
            content=str(row["content"]),
            importance=float(row["importance"]),
            confidence=float(row["confidence"]),
            source=str(row["source"]),
            conversation_id=str(row["conversation_id"]) or None,
            metadata=json.loads(row["metadata_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
