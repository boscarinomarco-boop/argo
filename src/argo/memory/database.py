import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from argo.memory.normalizer import MemoryNormalizer


class Database:
    """Manage ARGO's local SQLite database."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> None:
        """Create the database directory, tables and required migrations."""

        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connection() as connection:
            self._create_core_tables(connection)
            self._migrate_memories_table(connection)
            self._create_knowledge_tables(connection)
            self._create_productivity_tables(connection)
            self._create_indexes(connection)
            self._migrate()

    def _create_core_tables(self, connection: sqlite3.Connection) -> None:
        """Create tables that do not require schema migration."""

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK (
                    role IN ('system', 'user', 'assistant')
                ),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            );
            """
        )

    def _create_knowledge_tables(
        self,
        connection: sqlite3.Connection,
    ) -> None:
        """Create knowledge items and chunks tables."""

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS knowledge_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_uri TEXT,
                file_type TEXT,
                content_hash TEXT NOT NULL UNIQUE,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS knowledge_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                knowledge_item_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
                content TEXT NOT NULL,
                page_number INTEGER CHECK (
                    page_number IS NULL OR page_number >= 1
                ),
                token_count INTEGER NOT NULL DEFAULT 0 CHECK (
                    token_count >= 0
                ),
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                embedding TEXT,
                UNIQUE (knowledge_item_id, chunk_index),
                FOREIGN KEY (knowledge_item_id)
                    REFERENCES knowledge_items(id)
                    ON DELETE CASCADE
            );
            """
        )

    def _create_productivity_tables(
        self,
        connection: sqlite3.Connection,
    ) -> None:
        """Create local productivity tables."""

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                due_date TEXT,
                priority TEXT NOT NULL DEFAULT 'normal' CHECK (
                    priority IN ('low', 'normal', 'high')
                ),
                completed INTEGER NOT NULL DEFAULT 0 CHECK (
                    completed IN (0, 1)
                ),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS agenda_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                start_time TEXT,
                end_time TEXT,
                details TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    def _migrate_memories_table(
        self,
        connection: sqlite3.Connection,
    ) -> None:
        """Create or migrate the semantic memories table."""

        if not self._table_exists(connection, "memories"):
            self._create_memories_table(connection)
            return

        columns = self._get_table_columns(connection, "memories")

        required_columns = {
            "id",
            "category",
            "value",
            "normalized_value",
            "source",
            "confidence",
            "source_conversation_id",
            "created_at",
            "updated_at",
        }

        if required_columns.issubset(columns):
            return

        self._rebuild_memories_table(
            connection=connection,
            existing_columns=columns,
        )

    def _create_memories_table(
        self,
        connection: sqlite3.Connection,
    ) -> None:
        """Create the structured semantic memories table."""

        connection.execute(
            """
            CREATE TABLE memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL DEFAULT 'general',
                value TEXT NOT NULL,
                normalized_value TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'rule',
                confidence REAL NOT NULL DEFAULT 1.0 CHECK (
                    confidence >= 0.0
                    AND confidence <= 1.0
                ),
                source_conversation_id INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (
                    category,
                    normalized_value
                ),
                FOREIGN KEY (source_conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE SET NULL
            )
            """
        )

    def _rebuild_memories_table(
        self,
        connection: sqlite3.Connection,
        existing_columns: set[str],
    ) -> None:
        """Rebuild memories while preserving and normalizing existing data."""

        connection.execute("DROP TABLE IF EXISTS memories_legacy")
        connection.execute("ALTER TABLE memories RENAME TO memories_legacy")

        self._create_memories_table(connection)

        rows = connection.execute(
            """
            SELECT *
            FROM memories_legacy
            ORDER BY id ASC
            """
        ).fetchall()

        normalizer = MemoryNormalizer()

        for row in rows:
            value = self._read_memory_value(
                row=row,
                existing_columns=existing_columns,
            )
            display_value = normalizer.normalize_display_value(value)

            if not display_value:
                continue

            normalized_value = normalizer.normalize_for_comparison(display_value)

            category = self._read_text(
                row=row,
                columns=existing_columns,
                column="category",
                default="general",
            )
            source = self._read_text(
                row=row,
                columns=existing_columns,
                column="source",
                default="legacy",
            )
            confidence = self._read_confidence(
                row=row,
                columns=existing_columns,
            )
            source_conversation_id = self._read_optional_value(
                row=row,
                columns=existing_columns,
                column="source_conversation_id",
            )
            created_at = self._read_optional_value(
                row=row,
                columns=existing_columns,
                column="created_at",
            )
            updated_at = self._read_optional_value(
                row=row,
                columns=existing_columns,
                column="updated_at",
            )
            memory_id = self._read_optional_value(
                row=row,
                columns=existing_columns,
                column="id",
            )

            connection.execute(
                """
                INSERT INTO memories (
                    id,
                    category,
                    value,
                    normalized_value,
                    source,
                    confidence,
                    source_conversation_id,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    COALESCE(?, CURRENT_TIMESTAMP),
                    COALESCE(?, CURRENT_TIMESTAMP)
                )
                ON CONFLICT(category, normalized_value)
                DO UPDATE SET
                    value = excluded.value,
                    source = excluded.source,
                    confidence = MAX(
                        memories.confidence,
                        excluded.confidence
                    ),
                    source_conversation_id = COALESCE(
                        excluded.source_conversation_id,
                        memories.source_conversation_id
                    ),
                    updated_at = MAX(
                        memories.updated_at,
                        excluded.updated_at
                    )
                """,
                (
                    memory_id,
                    category,
                    display_value,
                    normalized_value,
                    source,
                    confidence,
                    source_conversation_id,
                    created_at,
                    updated_at,
                ),
            )

        connection.execute("DROP TABLE memories_legacy")

    def _create_indexes(self, connection: sqlite3.Connection) -> None:
        """Create indexes used by ARGO's persistence layer."""

        connection.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_conversation_id
            ON messages(conversation_id);

            CREATE INDEX IF NOT EXISTS idx_messages_created_at
            ON messages(created_at);

            CREATE INDEX IF NOT EXISTS idx_memories_category
            ON memories(category);

            CREATE INDEX IF NOT EXISTS idx_memories_value
            ON memories(value);

            CREATE INDEX IF NOT EXISTS idx_memories_normalized_value
            ON memories(normalized_value);

            CREATE INDEX IF NOT EXISTS idx_memories_source
            ON memories(source);

            CREATE INDEX IF NOT EXISTS idx_memories_source_conversation
            ON memories(source_conversation_id);

            CREATE INDEX IF NOT EXISTS idx_memories_updated_at
            ON memories(updated_at);

            CREATE INDEX IF NOT EXISTS idx_knowledge_items_title
            ON knowledge_items(title);

            CREATE INDEX IF NOT EXISTS idx_knowledge_items_source_type
            ON knowledge_items(source_type);

            CREATE INDEX IF NOT EXISTS idx_knowledge_items_source_uri
            ON knowledge_items(source_uri);

            CREATE INDEX IF NOT EXISTS idx_knowledge_items_content_hash
            ON knowledge_items(content_hash);

            CREATE INDEX IF NOT EXISTS idx_knowledge_items_updated_at
            ON knowledge_items(updated_at);

            CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_item
            ON knowledge_chunks(knowledge_item_id);

            CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_page
            ON knowledge_chunks(page_number);

            CREATE INDEX IF NOT EXISTS idx_tasks_due_date
            ON tasks(due_date);

            CREATE INDEX IF NOT EXISTS idx_tasks_completed
            ON tasks(completed);

            CREATE INDEX IF NOT EXISTS idx_agenda_items_event_date
            ON agenda_items(event_date);
            """
        )

    def _migrate(self) -> None:
        with self.connection() as connection:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(knowledge_chunks)").fetchall()
            }

            if "embedding" not in columns:
                connection.execute("ALTER TABLE knowledge_chunks ADD COLUMN embedding TEXT")

    @staticmethod
    def _read_memory_value(
        row: sqlite3.Row,
        existing_columns: set[str],
    ) -> str:
        """Read a memory value from current or legacy schemas."""

        if "value" in existing_columns:
            value = row["value"]
        elif "content" in existing_columns:
            value = row["content"]
        else:
            value = ""

        if value is None:
            return ""

        return str(value)

    @staticmethod
    def _read_text(
        row: sqlite3.Row,
        columns: set[str],
        column: str,
        default: str,
    ) -> str:
        """Read a required text value with a fallback."""

        if column not in columns:
            return default

        value = row[column]

        if value is None:
            return default

        text = str(value).strip()

        return text or default

    @staticmethod
    def _read_optional_value(
        row: sqlite3.Row,
        columns: set[str],
        column: str,
    ) -> object | None:
        """Read an optional value from a legacy row."""

        if column not in columns:
            return None

        return row[column]

    @staticmethod
    def _read_confidence(
        row: sqlite3.Row,
        columns: set[str],
    ) -> float:
        """Read and clamp a legacy confidence value."""

        if "confidence" not in columns:
            return 1.0

        raw_confidence = row["confidence"]

        if raw_confidence is None:
            return 1.0

        try:
            confidence = float(raw_confidence)
        except (TypeError, ValueError):
            return 1.0

        return max(0.0, min(confidence, 1.0))

    @staticmethod
    def _table_exists(
        connection: sqlite3.Connection,
        table_name: str,
    ) -> bool:
        """Return whether a table exists."""

        row = connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
              AND name = ?
            """,
            (table_name,),
        ).fetchone()

        return row is not None

    @staticmethod
    def _get_table_columns(
        connection: sqlite3.Connection,
        table_name: str,
    ) -> set[str]:
        """Return the column names defined by a table."""

        rows = connection.execute(f"PRAGMA table_info({table_name})").fetchall()

        return {str(row["name"]) for row in rows}

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Open a configured SQLite connection."""

        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")

        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
