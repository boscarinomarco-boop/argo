from pathlib import Path

import pytest

from argo.knowledge.models import KnowledgeChunk, KnowledgeItem, KnowledgeSourceType
from argo.knowledge.repository import KnowledgeRepository
from argo.memory.database import Database


@pytest.fixture
def repository(tmp_path: Path) -> KnowledgeRepository:
    database = Database(tmp_path / "argo.db")
    database.initialize()
    return KnowledgeRepository(database)


def make_item(content_hash: str = "hash-1") -> KnowledgeItem:
    return KnowledgeItem(
        title="ARGO manual",
        source_type=KnowledgeSourceType.FILE,
        source_uri="/tmp/manual.md",
        file_type="md",
        content_hash=content_hash,
        metadata={"author": "Marco"},
    )


def test_create_and_get_item(repository: KnowledgeRepository) -> None:
    item_id = repository.create_item(make_item())
    item = repository.get_item(item_id)
    assert item.id == item_id
    assert item.title == "ARGO manual"
    assert item.metadata == {"author": "Marco"}


def test_duplicate_hash_is_rejected(repository: KnowledgeRepository) -> None:
    repository.create_item(make_item())
    with pytest.raises(ValueError, match="already exists"):
        repository.create_item(make_item())


def test_get_item_by_hash(repository: KnowledgeRepository) -> None:
    repository.create_item(make_item())
    assert repository.get_item_by_hash("hash-1") is not None
    assert repository.get_item_by_hash("missing") is None


def test_list_update_and_delete_item(repository: KnowledgeRepository) -> None:
    first_id = repository.create_item(make_item("first"))
    second_id = repository.create_item(make_item("second"))
    assert {item.id for item in repository.list_items()} == {first_id, second_id}

    repository.update_item(
        first_id,
        KnowledgeItem(
            title="Updated",
            source_type=KnowledgeSourceType.NOTE,
            content_hash="first-updated",
        ),
    )
    assert repository.get_item(first_id).title == "Updated"

    repository.delete_item(second_id)
    with pytest.raises(ValueError, match="not found"):
        repository.get_item(second_id)


def test_replace_and_get_chunks(repository: KnowledgeRepository) -> None:
    item_id = repository.create_item(make_item())
    chunks = [
        KnowledgeChunk(item_id, 0, "First chunk", token_count=2),
        KnowledgeChunk(item_id, 1, "Second chunk", page_number=2, token_count=2),
    ]
    ids = repository.replace_chunks(item_id, chunks)
    assert len(ids) == 2
    stored = repository.get_chunks(item_id)
    assert [chunk.content for chunk in stored] == ["First chunk", "Second chunk"]
    assert stored[1].page_number == 2


def test_delete_item_cascades_chunks(repository: KnowledgeRepository) -> None:
    item_id = repository.create_item(make_item())
    repository.replace_chunks(item_id, [KnowledgeChunk(item_id, 0, "Chunk")])
    repository.delete_item(item_id)
    assert repository.get_chunks(item_id) == []
