import re

from argo.memory.extractors.base import BaseExtractor
from argo.memory.models import Memory, MemoryCategory


class LocationExtractor(BaseExtractor):
    """Extract the user's location."""

    PATTERNS = (
        r"\bvivo\s+a\s+([^.,;!?]+)",
        r"\babito\s+a\s+([^.,;!?]+)",
        r"\brisiedo\s+a\s+([^.,;!?]+)",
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

            value = match.group(1).strip()

            if not value:
                continue

            return [
                Memory(
                    category=MemoryCategory.LOCATION,
                    value=value,
                )
            ]

        return []
