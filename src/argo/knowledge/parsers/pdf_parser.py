from __future__ import annotations

from pathlib import Path

import fitz  # type: ignore[import-untyped]

from argo.knowledge.documents import DocumentSection, ParsedDocument


class PdfDocumentParser:
    supported_suffixes = frozenset({".pdf"})

    def parse(self, path: Path) -> ParsedDocument:
        resolved = path.expanduser().resolve()
        sections: list[DocumentSection] = []

        with fitz.open(resolved) as document:
            for index, page in enumerate(document):
                text = page.get_text("text").strip()
                if not text:
                    continue
                sections.append(
                    DocumentSection(
                        ordinal=index,
                        page_number=index + 1,
                        text=text,
                    )
                )

            page_count = document.page_count

        if not sections:
            raise ValueError(f"PDF contains no extractable text: {resolved}")

        stat = resolved.stat()
        return ParsedDocument(
            title=resolved.stem,
            source_path=resolved,
            file_type="pdf",
            sections=tuple(sections),
            metadata={
                "filename": resolved.name,
                "size_bytes": stat.st_size,
                "page_count": page_count,
            },
        )


class PdfParser:
    """Compatibility wrapper for the earlier PDF parser API."""

    def extract(self, path: str | Path) -> str:
        return PdfDocumentParser().parse(Path(path)).content
