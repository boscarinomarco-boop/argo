from __future__ import annotations

from argo.cognition.models import CognitiveRequest, IntentKind, UserIntent


class RuleBasedIntentClassifier:
    """Deterministic baseline classifier, replaceable by an LLM implementation."""

    _action_prefixes = (
        "crea ",
        "elimina ",
        "salva ",
        "invia ",
        "esegui ",
        "importa ",
        "aggiorna ",
    )
    _plan_markers = (
        "piano",
        "pianifica",
        "organizza",
        "roadmap",
        "strategia",
        "milestone",
    )

    def classify(self, request: CognitiveRequest) -> UserIntent:
        normalized = request.message.strip().casefold()
        if normalized.startswith(self._action_prefixes):
            return UserIntent(IntentKind.ACT, request.message, requires_tools=True, confidence=0.8)
        if any(marker in normalized for marker in self._plan_markers):
            return UserIntent(IntentKind.PLAN, request.message, confidence=0.75)
        return UserIntent(IntentKind.ANSWER, request.message, confidence=0.65)
