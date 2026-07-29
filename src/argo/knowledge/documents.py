from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True, frozen=True)
class DocumentSection:
    ordinal: int
    text: str
    page_number: int | None = None
    heading: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.ordinal < 0:
            raise ValueError("ordinal cannot be negative.")
        if not self.text.strip():
            raise ValueError("Document section text cannot be empty.")
        if self.page_number is not None and self.page_number < 1:
            raise ValueError("page_number must be greater than zero.")


@dataclass(slots=True, frozen=True)
class ParsedDocument:
    title: str
    source_path: Path
    file_type: str
    sections: tuple[DocumentSection, ...]
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Document title cannot be empty.")
        if not self.file_type.strip():
            raise ValueError("Document file_type cannot be empty.")
        if not self.sections:
            raise ValueError("Parsed document must contain at least one section.")

    @property
    def content(self) -> str:
        return "\n\n".join(section.text for section in self.sections)
