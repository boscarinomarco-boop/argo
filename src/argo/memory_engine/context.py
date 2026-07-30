from __future__ import annotations

from argo.cognition.models import CognitiveRequest, ContextItem, UserIntent
from argo.memory_engine.models import MemoryQuery
from argo.memory_engine.service import CognitiveMemoryService


class MemoryContextProvider:
    def __init__(self, service: CognitiveMemoryService, limit: int = 8) -> None:
        self._service = service
        self._limit = limit

    def retrieve(self, request: CognitiveRequest, intent: UserIntent) -> list[ContextItem]:
        del intent
        memories = self._service.recall(
            MemoryQuery(
                text=request.message,
                conversation_id=request.conversation_id,
                limit=self._limit,
                minimum_score=0.1,
            )
        )
        return [
            ContextItem(
                source=f"memory:{item.memory.kind.value}:{item.memory.id}",
                content=item.memory.content,
                score=item.score,
                metadata={
                    "kind": item.memory.kind.value,
                    "importance": item.memory.importance,
                    "confidence": item.memory.confidence,
                },
            )
            for item in memories
        ]
