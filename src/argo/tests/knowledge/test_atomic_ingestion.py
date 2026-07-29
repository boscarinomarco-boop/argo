from pathlib import Path
from typing import cast

import pytest

from argo.knowledge.embedder import Embedder
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.service import KnowledgeService
from argo.memory.database import Database


class FakeEmbedder:
    def embed(self, text: str) -> list[float]:
        return [float(len(text)), 1.0]


def test_import_is_deduplicated_and_reports_statistics(
    tmp_path: Path,
) -> None:
    database = Database(tmp_path / "argo.db")
    database.initialize()

    service = KnowledgeService(
        KnowledgeRepository(database),
        embedder=cast(Embedder, FakeEmbedder()),
    )

    document = tmp_path / "notes.txt"
    document.write_text("ARGO remembers useful project context.")

    first = service.import_file(document)
    second = service.import_file(document)

    assert first.duplicate is False
    assert second.duplicate is True
    assert second.item_id == first.item_id
    assert first.section_count == 1
    assert first.chunk_count >= 1
    assert first.character_count == len(document.read_text())
    assert first.elapsed_seconds >= 0.0
    assert len(service.repository.list_items()) == 1


def test_repository_rolls_back_item_when_chunk_insert_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database = Database(tmp_path / "argo.db")
    database.initialize()

    repository = KnowledgeRepository(database)
    service = KnowledgeService(
        repository,
        embedder=cast(Embedder, FakeEmbedder()),
    )

    document = tmp_path / "notes.txt"
    document.write_text("Atomic imports must leave no partial records.")

    def fail_serialization(
        value: list[float] | None,
    ) -> str | None:
        raise TypeError("simulated serialization failure")

    monkeypatch.setattr(
        repository,
        "_serialize_embedding",
        fail_serialization,
    )

    with pytest.raises(TypeError, match="simulated"):
        service.import_file(document)

    assert repository.list_items() == []
