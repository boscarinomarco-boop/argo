from pathlib import Path

import fitz  # type: ignore[import-untyped]
import pytest

from argo.knowledge.parsers.registry import DocumentParserRegistry


def test_registry_parses_text_file(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_text("# ARGO\nDocument intelligence", encoding="utf-8")

    document = DocumentParserRegistry().parse(path)

    assert document.file_type == "md"
    assert len(document.sections) == 1
    assert "Document intelligence" in document.sections[0].text


def test_registry_parses_pdf_and_preserves_page_numbers(tmp_path: Path) -> None:
    path = tmp_path / "manual.pdf"
    document = fitz.open()
    first = document.new_page()
    first.insert_text((72, 72), "Page one")
    second = document.new_page()
    second.insert_text((72, 72), "Page two")
    document.save(path)
    document.close()

    parsed = DocumentParserRegistry().parse(path)

    assert parsed.file_type == "pdf"
    assert [section.page_number for section in parsed.sections] == [1, 2]
    assert "Page one" in parsed.sections[0].text
    assert "Page two" in parsed.sections[1].text


def test_registry_rejects_unsupported_file(tmp_path: Path) -> None:
    path = tmp_path / "data.csv"
    path.write_text("a,b", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file type"):
        DocumentParserRegistry().parse(path)
