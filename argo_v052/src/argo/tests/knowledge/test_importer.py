from pathlib import Path

import pytest

from argo.knowledge.importer import TextFileImporter


def test_loads_text_file(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("  ARGO knowledge  ", encoding="utf-8")

    document = TextFileImporter().load(path)

    assert document.title == "notes"
    assert document.content == "ARGO knowledge"
    assert document.file_type == "txt"
    assert document.source_uri == str(path.resolve())
    assert document.metadata["filename"] == "notes.txt"


def test_loads_markdown_file(tmp_path: Path) -> None:
    path = tmp_path / "readme.md"
    path.write_text("# ARGO", encoding="utf-8")

    document = TextFileImporter().load(path)

    assert document.file_type == "md"
    assert document.content == "# ARGO"


def test_rejects_unsupported_file(tmp_path: Path) -> None:
    path = tmp_path / "document.pdf"
    path.write_bytes(b"not-a-pdf")

    with pytest.raises(ValueError, match="Unsupported file type"):
        TextFileImporter().load(path)


def test_rejects_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "empty.txt"
    path.write_text("   ", encoding="utf-8")

    with pytest.raises(ValueError, match="File is empty"):
        TextFileImporter().load(path)
