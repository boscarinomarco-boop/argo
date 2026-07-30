from __future__ import annotations

from dataclasses import dataclass

from argo.memory_engine.models import ConsolidationReport, MemoryKind, MemoryRecord
from argo.memory_engine.service import CognitiveMemoryService


@dataclass(frozen=True, slots=True)
class ConversationTurn:
    role: str
    content: str


class RuleBasedMemoryConsolidator:
    _PROFILE_MARKERS = ("mi chiamo ", "preferisco ", "vivo a ", "ho ")
    _PROCEDURAL_MARKERS = ("quando ", "di solito ", "il mio metodo ", "workflow")
    _REFLECTION_MARKERS = ("ho capito ", "ha funzionato ", "non ha funzionato ")

    def __init__(self, service: CognitiveMemoryService) -> None:
        self._service = service

    def consolidate(
        self,
        turns: list[ConversationTurn],
        conversation_id: str | None = None,
    ) -> ConsolidationReport:
        created = 0
        skipped = 0
        for turn in turns:
            content = " ".join(turn.content.split())
            kind = self._classify(turn.role, content)
            if kind is None or len(content) < 12:
                skipped += 1
                continue
            self._service.remember(
                MemoryRecord(
                    kind=kind,
                    content=content,
                    importance=0.7 if kind is MemoryKind.PROFILE else 0.55,
                    confidence=0.75,
                    source="conversation_consolidation",
                    conversation_id=conversation_id,
                )
            )
            created += 1
        return ConsolidationReport(
            inspected=len(turns),
            created=created,
            skipped=skipped,
        )

    def _classify(self, role: str, content: str) -> MemoryKind | None:
        normalized = content.casefold()
        if role == "user" and any(marker in normalized for marker in self._PROFILE_MARKERS):
            return MemoryKind.PROFILE
        if role == "user" and any(marker in normalized for marker in self._PROCEDURAL_MARKERS):
            return MemoryKind.PROCEDURAL
        if any(marker in normalized for marker in self._REFLECTION_MARKERS):
            return MemoryKind.REFLECTION
        if role == "user":
            return MemoryKind.EPISODIC
        return None
