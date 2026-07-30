from pathlib import Path

from argo.knowledge.chunker import TextChunker
from argo.knowledge.embedder import Embedder
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.service import KnowledgeService
from argo.memory.database import Database


class FakeEmbedder(Embedder):
    def embed(self, text: str) -> list[float]:
        return [float(len(text)), 1.0]


def create_service(tmp_path: Path) -> tuple[KnowledgeService, KnowledgeRepository]:
    database = Database(tmp_path / "argo.db")
    database.initialize()
    repository = KnowledgeRepository(database)
    service = KnowledgeService(
        repository=repository,
        chunker=TextChunker(chunk_size=3, overlap=1),
        embedder=FakeEmbedder(),
    )
    return service, repository


def test_import_file_persists_item_and_chunks(tmp_path: Path) -> None:
    service, repository = create_service(tmp_path)
    path = tmp_path / "notes.txt"
    path.write_text("one two three four five six", encoding="utf-8")

    result = service.import_file(path)

    item = repository.get_item(result.item_id)
    chunks = repository.get_chunks(result.item_id)

    assert result.duplicate is False
    assert result.chunk_count == 3
    assert item.title == "notes"
    assert item.file_type == "txt"
    assert [chunk.content for chunk in chunks] == [
        "one two three",
        "three four five",
        "five six",
    ]


def test_import_file_detects_duplicate_content(tmp_path: Path) -> None:
    service, repository = create_service(tmp_path)
    first = tmp_path / "first.txt"
    second = tmp_path / "second.md"
    first.write_text("ARGO   remembers this", encoding="utf-8")
    second.write_text("ARGO remembers this", encoding="utf-8")

    first_result = service.import_file(first)
    second_result = service.import_file(second)

    assert second_result.duplicate is True
    assert second_result.item_id == first_result.item_id
    assert len(repository.list_items()) == 1


def test_hash_is_deterministic_across_whitespace() -> None:
    first = KnowledgeService._hash_content("ARGO  remembers\nthis")
    second = KnowledgeService._hash_content("ARGO remembers this")

    assert first == second


def test_import_path_recursively_continues_after_parse_errors(tmp_path: Path) -> None:
    service, _ = create_service(tmp_path)
    nested = tmp_path / "docs" / "nested"
    nested.mkdir(parents=True)
    (tmp_path / "docs" / "first.txt").write_text("one two three", encoding="utf-8")
    (nested / "second.md").write_text("four five six", encoding="utf-8")
    (nested / "empty.txt").write_text("", encoding="utf-8")
    (nested / "ignored.csv").write_text("not supported", encoding="utf-8")

    result = service.import_path(tmp_path / "docs")

    assert result.imported_count == 2
    assert result.duplicate_count == 0
    assert len(result.failures) == 1
    assert result.failures[0].path.name == "empty.txt"
    assert result.skipped_files == 1


def test_import_path_can_disable_recursion(tmp_path: Path) -> None:
    service, _ = create_service(tmp_path)
    root = tmp_path / "docs"
    nested = root / "nested"
    nested.mkdir(parents=True)
    (root / "root.txt").write_text("root document", encoding="utf-8")
    (nested / "nested.txt").write_text("nested document", encoding="utf-8")

    result = service.import_path(root, recursive=False)

    assert result.imported_count == 1
    assert result.imported[0].title == "root"
    assert result.skipped_files == 0


def test_supported_suffixes_include_pdf_text_and_markdown(tmp_path: Path) -> None:
    service, _ = create_service(tmp_path)

    assert service.supported_suffixes() == frozenset({".md", ".markdown", ".pdf", ".txt"})
