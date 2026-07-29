from __future__ import annotations

from pathlib import Path

from argo.knowledge.documents import ParsedDocument
from argo.knowledge.parsers.base import DocumentParser
from argo.knowledge.parsers.pdf_parser import PdfDocumentParser
from argo.knowledge.parsers.text_parser import TextDocumentParser


class DocumentParserRegistry:
    def __init__(self, parsers: tuple[DocumentParser, ...] | None = None) -> None:
        self.parsers = parsers or (TextDocumentParser(), PdfDocumentParser())

    def parse(self, path: Path) -> ParsedDocument:
        resolved = path.expanduser().resolve()
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {resolved}")
        if not resolved.is_file():
            raise ValueError(f"Path is not a file: {resolved}")

        suffix = resolved.suffix.lower()
        for parser in self.parsers:
            if suffix in parser.supported_suffixes:
                return parser.parse(resolved)

        supported = sorted(
            suffix for parser in self.parsers for suffix in parser.supported_suffixes
        )
        raise ValueError(
            f"Unsupported file type {suffix or '<none>'!r}. Supported: {', '.join(supported)}."
        )
