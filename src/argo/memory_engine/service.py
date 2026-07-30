from __future__ import annotations

import re

from argo.memory_engine.models import MemoryQuery, MemoryRecord, RankedMemory
from argo.memory_engine.repository import CognitiveMemoryRepository


class CognitiveMemoryService:
    def __init__(self, repository: CognitiveMemoryRepository) -> None:
        self.repository = repository

    def remember(self, memory: MemoryRecord) -> MemoryRecord:
        return self.repository.upsert(memory)

    def recall(self, query: MemoryQuery) -> list[RankedMemory]:
        terms = set(self._tokens(query.text))
        ranked: list[RankedMemory] = []
        for memory in self.repository.list(query.kinds):
            if query.conversation_id is not None and memory.conversation_id not in {
                None,
                query.conversation_id,
            }:
                continue
            memory_terms = set(self._tokens(memory.content))
            lexical = len(terms & memory_terms) / max(len(terms), 1) if terms else 1.0
            score = min(
                1.0,
                lexical * 0.65 + memory.importance * 0.25 + memory.confidence * 0.10,
            )
            if score >= query.minimum_score:
                ranked.append(RankedMemory(memory=memory, score=score))
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[: query.limit]

    @staticmethod
    def _tokens(value: str) -> list[str]:
        return re.findall(r"[\wÀ-ÿ]+", value.casefold())
