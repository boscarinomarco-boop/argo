import re

from argo.memory.extractors.base import BaseExtractor
from argo.memory.models import Memory, MemoryCategory


class ProfessionExtractor(BaseExtractor):
    """Extract the user's profession."""

    def extract(self, text: str) -> list[Memory]:
        patterns = [
            (
                r"\blavoro come\s+([^.,;!?]+)",
                lambda value: value,
            ),
            (
                r"\bsono un\s+([^.,;!?]+)",
                lambda value: value,
            ),
            (
                r"\bsono una\s+([^.,;!?]+)",
                lambda value: value,
            ),
            (
                r"\bproduco musica\s+([^.,;!?]+)",
                lambda value: f"produttore di musica {value}",
            ),
        ]

        for pattern, formatter in patterns:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

            if match is None:
                continue

            value = formatter(match.group(1).strip())

            return [
                Memory(
                    category=MemoryCategory.PROFESSION,
                    value=value,
                )
            ]

        return []
