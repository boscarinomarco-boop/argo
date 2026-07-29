from __future__ import annotations

from pathlib import Path

import fitz  # type: ignore[import-untyped]


class PdfParser:
    def extract(self, path: str | Path) -> str:
        with fitz.open(path) as document:
            return "\n".join(
                page.get_text("text")
                for page in document
            )