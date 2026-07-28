from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True, frozen=True)
class ImportedDocument:
    title: str
    content: str
    source_uri: str
    file_type: str
    metadata: dict[str, object]


class TextFileImporter:
    """Load UTF-8 text and Markdown files from the local filesystem."""

    SUPPORTED_SUFFIXES = frozenset({".txt", ".md", ".markdown"})

    def load(self, path: Path) -> ImportedDocument:
        resolved_path = path.expanduser().resolve()

        if not resolved_path.exists():
            raise FileNotFoundError(f"File not found: {resolved_path}")
        if not resolved_path.is_file():
            raise ValueError(f"Path is not a file: {resolved_path}")

        suffix = resolved_path.suffix.lower()
        if suffix not in self.SUPPORTED_SUFFIXES:
            supported = ", ".join(sorted(self.SUPPORTED_SUFFIXES))
            raise ValueError(
                f"Unsupported file type {suffix or '<none>'!r}. Supported: {supported}."
            )

        try:
            content = resolved_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"File is not valid UTF-8: {resolved_path}") from error

        normalized_content = content.strip()
        if not normalized_content:
            raise ValueError(f"File is empty: {resolved_path}")

        stat = resolved_path.stat()

        return ImportedDocument(
            title=resolved_path.stem,
            content=normalized_content,
            source_uri=str(resolved_path),
            file_type=suffix.removeprefix("."),
            metadata={
                "filename": resolved_path.name,
                "size_bytes": stat.st_size,
            },
        )
