from __future__ import annotations

from pathlib import Path
from typing import Protocol

from argo.knowledge.documents import ParsedDocument


class DocumentParser(Protocol):
    supported_suffixes: frozenset[str]

    def parse(self, path: Path) -> ParsedDocument: ...
