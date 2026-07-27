from argo.memory.extractors.base import BaseExtractor
from argo.memory.extractors.identity import IdentityExtractor
from argo.memory.extractors.location import LocationExtractor
from argo.memory.extractors.profession import ProfessionExtractor
from argo.memory.extractors.software import SoftwareExtractor
from argo.memory.models import Memory
from argo.memory.normalizer import MemoryNormalizer


class MemoryEngine:
    """Extract semantic memories from free text."""

    def __init__(
        self,
        extractors: list[BaseExtractor] | None = None,
        normalizer: MemoryNormalizer | None = None,
    ) -> None:
        self._extractors = extractors or [
            IdentityExtractor(),
            ProfessionExtractor(),
            SoftwareExtractor(),
            LocationExtractor(),
        ]

        self._normalizer = normalizer or MemoryNormalizer()

    def extract(self, text: str) -> list[Memory]:
        memories: list[Memory] = []

        for extractor in self._extractors:
            memories.extend(extractor.extract(text))

        return self._deduplicate(memories)

    def _deduplicate(self, memories: list[Memory]) -> list[Memory]:
        result: list[Memory] = []
        seen: set[str] = set()

        for memory in memories:
            normalized = self._normalizer.normalize(memory)

            if not normalized.value:
                continue

            key = self._normalizer.build_key(normalized)

            if key in seen:
                continue

            seen.add(key)
            result.append(normalized)

        return result
