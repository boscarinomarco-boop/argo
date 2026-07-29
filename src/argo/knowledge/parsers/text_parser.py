from __future__ import annotations

from pathlib import Path

from argo.knowledge.documents import DocumentSection, ParsedDocument


class TextDocumentParser:
    supported_suffixes = frozenset({".txt", ".md", ".markdown"})

    def parse(self, path: Path) -> ParsedDocument:
        resolved = path.expanduser().resolve()
        try:
            content = resolved.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError as error:
            raise ValueError(f"File is not valid UTF-8: {resolved}") from error

        if not content:
            raise ValueError(f"File is empty: {resolved}")

        stat = resolved.stat()
        return ParsedDocument(
            title=resolved.stem,
            source_path=resolved,
            file_type=resolved.suffix.lower().removeprefix("."),
            sections=(DocumentSection(ordinal=0, text=content),),
            metadata={"filename": resolved.name, "size_bytes": stat.st_size},
        )
