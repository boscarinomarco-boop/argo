from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class KnowledgeDecision:
    """Decision describing whether the knowledge base should be queried."""

    enabled: bool
    reason: str


class KnowledgeQueryPolicy:
    """Avoid RAG for turns that are unambiguously conversational.

    The policy is intentionally conservative: when a turn is not clearly social,
    conversational, or a simple assistant-control request, knowledge retrieval
    remains enabled.
    """

    _CONVERSATIONAL_PATTERNS = (
        re.compile(r"^(ciao|salve|buongiorno|buonasera|ehi|hey|hello)[!.? ]*$", re.I),
        re.compile(r"^(grazie|grazie mille|perfetto|ottimo|ok|okay|va bene)[!.? ]*$", re.I),
        re.compile(r"^(come stai|come va|tutto bene)\??$", re.I),
        re.compile(r"^(chi sei|come ti chiami|cosa sai fare|che cosa sai fare)\??$", re.I),
        re.compile(r"^(ripeti|ripeti per favore|parla più piano|parla piu piano)[!.? ]*$", re.I),
        re.compile(r"^(sì|si|no|certo|esatto|continua|vai|procedi)[!.? ]*$", re.I),
    )

    def decide(self, query: str) -> KnowledgeDecision:
        normalized = " ".join(query.strip().split())
        if not normalized:
            return KnowledgeDecision(enabled=False, reason="empty-query")

        if any(pattern.fullmatch(normalized) for pattern in self._CONVERSATIONAL_PATTERNS):
            return KnowledgeDecision(enabled=False, reason="conversational")

        return KnowledgeDecision(enabled=True, reason="potentially-factual")


__all__ = ["KnowledgeDecision", "KnowledgeQueryPolicy"]
