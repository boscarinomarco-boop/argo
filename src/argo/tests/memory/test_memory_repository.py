import sqlite3
from pathlib import Path

import pytest

from argo.memory.database import Database
from argo.memory.memory_repository import SemanticMemoryRepository
from argo.memory.models import Memory, MemoryCategory


def create_repository(
    tmp_path: Path,
) -> tuple[SemanticMemoryRepository, Path]:
    database_path = tmp_path / "argo.db"
    database = Database(database_path)
    database.initialize()

    return SemanticMemoryRepository(database), database_path


def test_upsert_inserts_normalized_memory(
    tmp_path: Path,
) -> None:
    repository, database_path = create_repository(tmp_path)

    memory_id = repository.upsert(
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="  Ableton   Live 12  ",
        )
    )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        row = connection.execute(
            """
            SELECT
                id,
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
    assert memory_id == row["id"]
    assert row["category"] == "software"
    assert row["value"] == "Ableton Live 12"
    assert row["normalized_value"] == "ableton live 12"
    assert row["source"] == "rule"
    assert row["confidence"] == 1.0


def test_upsert_updates_equivalent_memory(
    tmp_path: Path,
) -> None:
    repository, database_path = create_repository(tmp_path)

    first_id = repository.upsert(
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="Ableton Live 12",
            source="rule",
            confidence=0.7,
        )
    )

    second_id = repository.upsert(
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="  ableton   LIVE 12 ",
            source="manual",
            confidence=0.9,
        )
    )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                category,
                value,
                normalized_value,
                source,
                confidence
            FROM memories
            """
        ).fetchall()
    finally:
        connection.close()

    assert first_id == second_id
    assert len(rows) == 1

    assert rows[0]["id"] == first_id
    assert rows[0]["category"] == "software"
    assert rows[0]["value"] == "ableton LIVE 12"
    assert rows[0]["normalized_value"] == "ableton live 12"
    assert rows[0]["source"] == "manual"
    assert rows[0]["confidence"] == 0.9


def test_upsert_preserves_higher_confidence(
    tmp_path: Path,
) -> None:
    repository, database_path = create_repository(tmp_path)

    repository.upsert(
        Memory(
            category=MemoryCategory.LOCATION,
            value="Brescia",
            confidence=1.0,
        )
    )

    repository.upsert(
        Memory(
            category=MemoryCategory.LOCATION,
            value="brescia",
            confidence=0.4,
        )
    )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        row = connection.execute(
            """
            SELECT confidence
            FROM memories
            """
        ).fetchone()
    finally:
        connection.close()

    assert row is not None
    assert row["confidence"] == 1.0


def test_upsert_many_normalizes_and_deduplicates_input(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    memory_ids = repository.upsert_many(
        [
            Memory(
                category=MemoryCategory.SOFTWARE,
                value="Ableton Live 12",
            ),
            Memory(
                category=MemoryCategory.SOFTWARE,
                value="  ableton   live 12 ",
            ),
            Memory(
                category=MemoryCategory.LOCATION,
                value="Brescia",
            ),
        ]
    )

    memories = repository.get_memories()

    assert len(memory_ids) == 2
    assert len(memories) == 2

    categories = {memory.category for memory in memories}

    assert MemoryCategory.SOFTWARE in categories
    assert MemoryCategory.LOCATION in categories


def test_upsert_rejects_empty_memory(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    with pytest.raises(
        ValueError,
        match="Memory value cannot be empty",
    ):
        repository.upsert(
            Memory(
                category=MemoryCategory.GENERAL,
                value="   ",
            )
        )


def test_add_memory_is_alias_for_upsert(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    first_id = repository.add_memory(
        Memory(
            category=MemoryCategory.PROJECT,
            value="ARGO",
        )
    )

    second_id = repository.upsert(
        Memory(
            category=MemoryCategory.PROJECT,
            value="argo",
        )
    )

    assert first_id == second_id
    assert len(repository.get_memories()) == 1


def test_add_memories_is_alias_for_upsert_many(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    memory_ids = repository.add_memories(
        [
            Memory(
                category=MemoryCategory.IDENTITY,
                value="Marco",
            ),
            Memory(
                category=MemoryCategory.LOCATION,
                value="Brescia",
            ),
        ]
    )

    assert len(memory_ids) == 2
    assert len(repository.get_memories()) == 2


def test_list_memories_includes_normalized_value(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    repository.upsert(
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="Ableton Live 12",
        )
    )

    rows = repository.list_memories()

    assert len(rows) == 1
    assert rows[0]["category"] == "software"
    assert rows[0]["value"] == "Ableton Live 12"
    assert rows[0]["normalized_value"] == "ableton live 12"


def test_get_memories_returns_domain_models(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    repository.upsert(
        Memory(
            category=MemoryCategory.PREFERENCE,
            value="Istruzioni precise",
            source="rule",
            confidence=0.8,
        )
    )

    memories = repository.get_memories()

    assert len(memories) == 1
    assert memories[0] == Memory(
        category=MemoryCategory.PREFERENCE,
        value="Istruzioni precise",
        source="rule",
        confidence=0.8,
    )


def test_delete_memory_removes_existing_memory(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    memory_id = repository.upsert(
        Memory(
            category=MemoryCategory.IDENTITY,
            value="Marco",
        )
    )

    repository.delete_memory(memory_id)

    assert repository.get_memories() == []


def test_delete_memory_raises_for_unknown_id(
    tmp_path: Path,
) -> None:
    repository, _ = create_repository(tmp_path)

    with pytest.raises(
        ValueError,
        match="Memory 999 not found",
    ):
        repository.delete_memory(999)
