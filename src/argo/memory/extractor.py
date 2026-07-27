import re

from argo.memory.models import Memory, MemoryCategory


class MemoryExtractor:
    def extract(
        self,
        text: str,
    ) -> list[Memory]:
        memories: list[Memory] = []

        patterns = [
            (
                MemoryCategory.IDENTITY,
                r"mi chiamo\s+([A-ZÀ-Ý][a-zà-ÿ]+)"
            ),
            (
                MemoryCategory.PROFESSION,
                r"sono (?:un|una)\s+([^.,]+)",
            ),
            (
                MemoryCategory.LOCATION,
                r"vivo a\s+([^.,]+)",
            ),
            (
                MemoryCategory.SOFTWARE,
                r"uso\s+([^.,]+)",
            ),
        ]

        for category, pattern in patterns:
            for match in re.finditer(
                pattern,
                text,
                flags=re.IGNORECASE,
            ):
                value = match.group(1).strip()

                memories.append(
                    Memory(
                        category=category,
                        value=value,
                    )
                )

        return self._deduplicate(memories)

    @staticmethod
    def _deduplicate(
        memories: list[Memory],
    ) -> list[Memory]:
        seen: set[tuple[MemoryCategory, str]] = set()
        result: list[Memory] = []

        for memory in memories:
            key = (
                memory.category,
                memory.value.lower(),
            )

            if key in seen:
                continue

            seen.add(key)
            result.append(memory)

        return result