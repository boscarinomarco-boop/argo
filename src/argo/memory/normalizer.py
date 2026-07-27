import re
import unicodedata

from argo.memory.models import Memory


class MemoryNormalizer:
    """Normalize semantic memories before persistence."""

    _WHITESPACE_PATTERN = re.compile(r"\s+")
    _SPACE_BEFORE_PUNCTUATION_PATTERN = re.compile(r"\s+([,.;:!?])")

    def normalize(self, memory: Memory) -> Memory:
        """Return a cleaned copy of a semantic memory."""

        value = self.normalize_display_value(memory.value)

        return Memory(
            category=memory.category,
            value=value,
            source=memory.source.strip() or "rule",
            confidence=self.normalize_confidence(memory.confidence),
        )

    def normalize_many(self, memories: list[Memory]) -> list[Memory]:
        """Normalize and deduplicate a collection of memories."""

        normalized_memories: list[Memory] = []
        seen_keys: set[str] = set()

        for memory in memories:
            normalized_memory = self.normalize(memory)
            key = self.build_key(normalized_memory)

            if not normalized_memory.value:
                continue

            if key in seen_keys:
                continue

            seen_keys.add(key)
            normalized_memories.append(normalized_memory)

        return normalized_memories

    def build_key(self, memory: Memory) -> str:
        """Build a stable key for memory comparison."""

        normalized_value = self.normalize_for_comparison(memory.value)

        return f"{memory.category.value}:{normalized_value}"

    def normalize_display_value(self, value: str) -> str:
        """Clean a value while preserving its readable form."""

        normalized = unicodedata.normalize("NFKC", value)
        normalized = self._WHITESPACE_PATTERN.sub(" ", normalized)
        normalized = self._SPACE_BEFORE_PUNCTUATION_PATTERN.sub(
            r"\1",
            normalized,
        )

        return normalized.strip(" \t\r\n,;")

    def normalize_for_comparison(self, value: str) -> str:
        """Normalize a value for case-insensitive comparison."""

        normalized = self.normalize_display_value(value)
        normalized = unicodedata.normalize("NFKC", normalized)
        normalized = normalized.casefold()

        return normalized

    @staticmethod
    def normalize_confidence(confidence: float) -> float:
        """Clamp confidence to the supported range."""

        return max(0.0, min(float(confidence), 1.0))
