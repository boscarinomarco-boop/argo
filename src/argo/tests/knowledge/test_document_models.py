from pathlib import Path

import pytest

from argo.knowledge.documents import DocumentSection, ParsedDocument


def test_parsed_document_combines_sections() -> None:
    document = ParsedDocument(
        title="Manual",
        source_path=Path("manual.pdf"),
        file_type="pdf",
        sections=(
            DocumentSection(ordinal=0, page_number=1, text="First page"),
            DocumentSection(ordinal=1, page_number=2, text="Second page"),
        ),
    )

    assert document.content == "First page\n\nSecond page"


def test_document_section_rejects_invalid_page() -> None:
    with pytest.raises(ValueError, match="page_number"):
        DocumentSection(ordinal=0, page_number=0, text="Invalid")
