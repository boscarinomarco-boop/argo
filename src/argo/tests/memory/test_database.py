import sqlite3
from pathlib import Path

from argo.memory.database import Database


def get_columns(database_path: Path, table_name: str) -> set[str]:
    connection = sqlite3.connect(database_path)

    try:
        rows = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    finally:
        connection.close()

    return {str(row[1]) for row in rows}


def get_unique_index_columns(
    database_path: Path,
    table_name: str,
) -> list[list[str]]:
    connection = sqlite3.connect(database_path)

    try:
        indexes = connection.execute(f"PRAGMA index_list({table_name})").fetchall()

        unique_indexes: list[list[str]] = []

        for index in indexes:
            index_name = str(index[1])
            is_unique = bool(index[2])

            if not is_unique:
                continue

            columns = connection.execute(f"PRAGMA index_info('{index_name}')").fetchall()

            unique_indexes.append([str(column[2]) for column in columns])
    finally:
        connection.close()

    return unique_indexes


def test_initialize_creates_normalized_value_column(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "argo.db"
    database = Database(database_path)

    database.initialize()

    columns = get_columns(database_path, "memories")

    assert "normalized_value" in columns


def test_initialize_creates_unique_normalized_constraint(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "argo.db"
    database = Database(database_path)

    database.initialize()

    unique_indexes = get_unique_index_columns(
        database_path=database_path,
        table_name="memories",
    )

    assert [
        "category",
        "normalized_value",
    ] in unique_indexes


def test_initialize_migrates_and_deduplicates_memories(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "argo.db"

    connection = sqlite3.connect(database_path)

    try:
        connection.executescript(
            """
            CREATE TABLE conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL DEFAULT 'general',
                value TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'rule',
                confidence REAL NOT NULL DEFAULT 1.0,
                source_conversation_id INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        connection.execute(
            """
            INSERT INTO memories (
                category,
                value,
                source,
                confidence
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                "software",
                "Ableton Live 12",
                "rule",
                0.8,
            ),
        )

        connection.execute(
            """
            INSERT INTO memories (
                category,
                value,
                source,
                confidence
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                "software",
                "  ableton   LIVE 12  ",
                "rule",
                1.0,
            ),
        )

        connection.commit()
    finally:
        connection.close()

    database = Database(database_path)
    database.initialize()

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            """
            SELECT
                category,
                value,
                normalized_value,
                confidence
            FROM memories
            """
        ).fetchall()
    finally:
        connection.close()

    assert len(rows) == 1
    assert rows[0]["category"] == "software"
    assert rows[0]["value"] == "ableton LIVE 12"
    assert rows[0]["normalized_value"] == "ableton live 12"
    assert rows[0]["confidence"] == 1.0


def test_initialize_migrates_content_legacy_schema(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "argo.db"

    connection = sqlite3.connect(database_path)

    try:
        connection.execute(
            """
            CREATE TABLE memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                category TEXT
            )
            """
        )

        connection.execute(
            """
            INSERT INTO memories (
                content,
                category
            )
            VALUES (?, ?)
            """,
            (
                "  Brescia  ",
                "location",
            ),
        )

        connection.commit()
    finally:
        connection.close()

    database = Database(database_path)
    database.initialize()

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        row = connection.execute(
            """
            SELECT
                category,
                value,
                normalized_value,
                source,
                confidence
            FROM memories
            """
        ).fetchone()
    finally:
        connection.close()

    assert row is not None
    assert row["category"] == "location"
    assert row["value"] == "Brescia"
    assert row["normalized_value"] == "brescia"
    assert row["source"] == "legacy"
    assert row["confidence"] == 1.0


def test_database_rejects_equivalent_duplicate_memories(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "argo.db"
    database = Database(database_path)

    database.initialize()

    connection = sqlite3.connect(database_path)

    try:
        connection.execute(
            """
            INSERT INTO memories (
                category,
                value,
                normalized_value
            )
            VALUES (?, ?, ?)
            """,
            (
                "software",
                "Ableton Live 12",
                "ableton live 12",
            ),
        )

        try:
            connection.execute(
                """
                INSERT INTO memories (
                    category,
                    value,
                    normalized_value
                )
                VALUES (?, ?, ?)
                """,
                (
                    "software",
                    "ableton LIVE 12",
                    "ableton live 12",
                ),
            )
        except sqlite3.IntegrityError:
            duplicate_rejected = True
        else:
            duplicate_rejected = False
    finally:
        connection.close()

    assert duplicate_rejected is True


def test_initialize_is_idempotent(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "argo.db"
    database = Database(database_path)

    database.initialize()
    database.initialize()

    columns = get_columns(database_path, "memories")

    assert "normalized_value" in columns
