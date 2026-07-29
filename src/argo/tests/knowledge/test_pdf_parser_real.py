from pathlib import Path

import fitz  # type: ignore[import-untyped]

from argo.knowledge.parsers.pdf_parser import PdfParser


def test_extract_text(tmp_path: Path):
    pdf = tmp_path / "sample.pdf"

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello ARGO")
    doc.save(pdf)
    doc.close()

    parser = PdfParser()
    text = parser.extract(pdf)

    assert "Hello ARGO" in text
