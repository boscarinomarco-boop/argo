import re

from argo.memory.extractors.base import BaseExtractor
from argo.memory.models import Memory, MemoryCategory


class SoftwareExtractor(BaseExtractor):
    """Extract software mentioned by the user."""

    PATTERNS = (
        r"\buso\s+([^.,;!?]+)",
        r"\butilizzo\s+([^.,;!?]+)",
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

            value = match.group(1)

            value = re.split(
                r"\s+e\s+",
                value,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0]

            value = value.strip()

            if not value:
                continue

            return [
                Memory(
                    category=MemoryCategory.SOFTWARE,
                    value=value,
                )
            ]

        return []
