import re

from argo.memory.extractors.base import BaseExtractor
from argo.memory.models import Memory, MemoryCategory


class IdentityExtractor(BaseExtractor):
    """Extract the user's identity."""

    PATTERNS = (
        r"\bmi chiamo\s+([A-Za-zÀ-ÖØ-öø-ÿ'’-]+)",
        r"\bil mio nome è\s+([A-Za-zÀ-ÖØ-öø-ÿ'’-]+)",
    )

    def extract(self, text: str) -> list[Memory]:
        for pattern in self.PATTERNS:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

            if match is None:
                continue

            name = match.group(1).strip()

            if not name:
                continue

            return [
                Memory(
                    category=MemoryCategory.IDENTITY,
                    value=name.capitalize(),
                )
            ]

        return []
