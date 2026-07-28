import re
import unicodedata
from dataclasses import dataclass

from argo.memory.models import Memory, MemoryCategory


@dataclass(frozen=True, slots=True)
class RankedMemory:
    """A semantic memory with its retrieval relevance score."""

    memory: Memory
    score: float


class MemoryRetriever:
    """Select semantic memories relevant to a user message."""

    _WORD_PATTERN = re.compile(r"[a-z0-9à-ÿ]+")
    _STOP_WORDS = {
        "a",
        "ad",
        "al",
        "alla",
        "alle",
        "anche",
        "che",
        "chi",
        "come",
        "con",
        "da",
        "dal",
        "dalla",
        "delle",
        "di",
        "e",
        "è",
        "gli",
        "ha",
        "hai",
        "ho",
        "i",
        "il",
        "in",
        "io",
        "la",
        "le",
        "lo",
        "ma",
        "mi",
        "ne",
        "nel",
        "nella",
        "non",
        "o",
        "per",
        "più",
        "quale",
        "quali",
        "quello",
        "questa",
        "questo",
        "se",
        "sono",
        "su",
        "un",
        "una",
    }

    _CATEGORY_HINTS = {
        MemoryCategory.IDENTITY: {
            "chi",
            "chiamo",
            "nome",
            "identità",
        },
        MemoryCategory.PROFESSION: {
            "lavoro",
            "professione",
            "mestiere",
            "carriera",
            "faccio",
        },
        MemoryCategory.LOCATION: {
            "abito",
            "città",
            "dove",
            "luogo",
            "vivo",
        },
        MemoryCategory.SOFTWARE: {
            "app",
            "programma",
            "software",
            "strumento",
            "uso",
        },
        MemoryCategory.PROJECT: {
            "progetto",
            "argo",
            "costruendo",
            "sviluppando",
        },
    }

    _ALWAYS_USE_CATEGORIES = {
        MemoryCategory.IDENTITY,
    }

    def __init__(
        self,
        *,
        limit: int = 8,
        minimum_score: float = 1.0,
    ) -> None:
        if limit < 0:
            raise ValueError("Memory retrieval limit cannot be negative.")

        if minimum_score < 0:
            raise ValueError(
                "Memory retrieval minimum score cannot be negative."
            )

        self._limit = limit
        self._minimum_score = minimum_score

    def retrieve(
        self,
        query: str,
        memories: list[Memory],
    ) -> list[Memory]:
        """Return memories ordered by relevance to the query."""

        if not query.strip() or not memories or self._limit == 0:
            return []

        query_tokens = self._tokenize(query)
        ranked: list[tuple[float, int, Memory]] = []

        for position, memory in enumerate(memories):
            score = self._score(
                query_tokens=query_tokens,
                memory=memory,
            )

            if score < self._minimum_score:
                continue

            ranked.append(
                (
                    score,
                    -position,
                    memory,
                )
            )

        ranked.sort(
            key=lambda item: (
                item[0],
                item[1],
            ),
            reverse=True,
        )

        return [
            memory
            for _, _, memory in ranked[: self._limit]
        ]

    def rank(
        self,
        query: str,
        memories: list[Memory],
    ) -> list[RankedMemory]:
        """Return relevant memories with their scores."""

        query_tokens = self._tokenize(query)
        ranked: list[tuple[float, int, Memory]] = []

        for position, memory in enumerate(memories):
            score = self._score(
                query_tokens=query_tokens,
                memory=memory,
            )

            if score < self._minimum_score:
                continue

            ranked.append(
                (
                    score,
                    -position,
                    memory,
                )
            )

        ranked.sort(
            key=lambda item: (
                item[0],
                item[1],
            ),
            reverse=True,
        )

        return [
            RankedMemory(
                memory=memory,
                score=score,
            )
            for score, _, memory in ranked[: self._limit]
        ]

    def _score(
            self,
            *,
            query_tokens: set[str],
            memory: Memory,
    ) -> float:
        memory_tokens = self._tokenize(memory.value)
        overlap = query_tokens.intersection(memory_tokens)

        score = float(len(overlap) * 3)

        hints = self._CATEGORY_HINTS.get(
            memory.category,
            set(),
        )

        if query_tokens.intersection(hints):
            score += 4.0

        if memory.category in self._ALWAYS_USE_CATEGORIES:
            score += 1.0

        if score > 0:
            score += max(
                0.0,
                min(float(memory.confidence), 1.0),
            )

        return score

    @classmethod
    def _tokenize(cls, text: str) -> set[str]:
        normalized = unicodedata.normalize(
            "NFKC",
            text,
        ).casefold()

        return {
            token
            for token in cls._WORD_PATTERN.findall(normalized)
            if token not in cls._STOP_WORDS
            and len(token) > 1
        }