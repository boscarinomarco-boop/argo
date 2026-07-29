from pathlib import Path
from typing import cast

from argo.memory.database import Database
from argo.memory.engine import MemoryEngine
from argo.memory.memory_repository import SemanticMemoryRepository
from argo.memory.models import MemoryCategory
from argo.services.memory_service import MemoryService


def create_memory_service(
    tmp_path: Path,
) -> tuple[MemoryService, Database]:
    database = Database(tmp_path / "argo.db")
    database.initialize()

    repository = SemanticMemoryRepository(database)
    engine = MemoryEngine()

    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    return service, database


def create_conversation(database: Database) -> int:
    """Create a valid conversation for foreign-key integration tests."""

    with database.connection() as connection:
        columns = connection.execute(
            """
            PRAGMA table_info(conversations)
            """
        ).fetchall()

        required_columns = [
            column
            for column in columns
            if int(column["notnull"]) == 1
            and column["dflt_value"] is None
            and int(column["pk"]) == 0
        ]

        if not required_columns:
            cursor = connection.execute(
                """
                INSERT INTO conversations DEFAULT VALUES
                """
            )
        else:
            column_names: list[str] = []
            values: list[object] = []

            for column in required_columns:
                column_name = str(column["name"])
                column_type = str(column["type"]).upper()

                column_names.append(column_name)

                if "INT" in column_type:
                    values.append(0)
                elif any(
                    numeric_type in column_type
                    for numeric_type in (
                        "REAL",
                        "FLOAT",
                        "DOUBLE",
                        "NUMERIC",
                        "DECIMAL",
                    )
                ):
                    values.append(0.0)
                elif "BLOB" in column_type:
                    values.append(b"")
                else:
                    values.append("Test conversation")

            placeholders = ", ".join("?" for _ in column_names)
            columns_sql = ", ".join(column_names)

            cursor = connection.execute(
                f"""
                INSERT INTO conversations ({columns_sql})
                VALUES ({placeholders})
                """,
                values,
            )

        conversation_id = cursor.lastrowid

    if conversation_id is None:
        raise RuntimeError("Unable to create test conversation.")

    return int(conversation_id)


def test_learn_persists_extracted_memories(
    tmp_path: Path,
) -> None:
    service, _ = create_memory_service(tmp_path)

    learned = service.learn(
        "Mi chiamo Marco. Produco musica hip hop. Uso Ableton Live 12. Vivo a Brescia."
    )

    persisted = service.all()

    assert len(learned) == 4
    assert len(persisted) == 4

    categories = {memory.category for memory in persisted}

    assert MemoryCategory.IDENTITY in categories
    assert MemoryCategory.PROFESSION in categories
    assert MemoryCategory.SOFTWARE in categories
    assert MemoryCategory.LOCATION in categories


def test_learn_does_not_persist_equivalent_duplicates(
    tmp_path: Path,
) -> None:
    service, _ = create_memory_service(tmp_path)

    service.learn("Uso Ableton Live 12.")

    service.learn("Uso   ableton   LIVE 12.")

    persisted = service.all()

    software_memories = [
        memory for memory in persisted if memory.category == MemoryCategory.SOFTWARE
    ]

    assert len(software_memories) == 1
    assert software_memories[0].value == "ableton LIVE 12"


def test_records_exposes_persistence_metadata(
    tmp_path: Path,
) -> None:
    service, database = create_memory_service(tmp_path)
    conversation_id = create_conversation(database)

    service.learn(
        "Vivo a Brescia.",
        source_conversation_id=conversation_id,
    )

    records = service.records()

    assert len(records) == 1
    assert records[0]["category"] == "location"
    assert records[0]["value"] == "Brescia"
    assert records[0]["normalized_value"] == "brescia"
    assert records[0]["source_conversation_id"] == conversation_id


def test_forget_removes_persisted_memory(
    tmp_path: Path,
) -> None:
    service, _ = create_memory_service(tmp_path)

    service.learn("Mi chiamo Marco.")

    records = service.records()
    memory_id = cast(int, records[0]["id"])

    service.forget(memory_id)

    assert service.all() == []
