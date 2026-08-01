from __future__ import annotations

import time
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SessionDecision:
    """Decision about whether an utterance belongs to the active voice session."""

    accepted: bool
    ended: bool = False


class VoiceConversationSession:
    """Track a short follow-up window after a wake-word activation."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 20.0,
        max_followup_turns: int = 6,
        end_phrases: tuple[str, ...] = ("grazie", "basta", "stop", "a dopo"),
    ) -> None:
        self._timeout_seconds = timeout_seconds
        self._max_followup_turns = max_followup_turns
        self._end_phrases = tuple(self._normalize(item) for item in end_phrases)
        self._active = False
        self._last_activity = 0.0
        self._remaining_followups = 0

    @property
    def active(self) -> bool:
        if self._active and self._expired():
            self.close()
        return self._active

    @property
    def remaining_followups(self) -> int:
        return self._remaining_followups

    def open(self) -> None:
        self._active = True
        self._last_activity = time.monotonic()
        self._remaining_followups = self._max_followup_turns

    def touch(self) -> None:
        if self._active:
            self._last_activity = time.monotonic()

    def close(self) -> None:
        self._active = False
        self._remaining_followups = 0
        self._last_activity = 0.0

    def accept_followup(self, transcription: str) -> SessionDecision:
        """Accept a wake-word-free follow-up while the session is active."""

        if not self.active:
            return SessionDecision(accepted=False)

        normalized = self._normalize(transcription)
        if self._is_end_phrase(normalized):
            self.close()
            return SessionDecision(accepted=False, ended=True)

        if self._remaining_followups <= 0:
            self.close()
            return SessionDecision(accepted=False)

        self._remaining_followups -= 1
        self._last_activity = time.monotonic()
        return SessionDecision(accepted=True)

    def _expired(self) -> bool:
        if not self._active:
            return False
        return time.monotonic() - self._last_activity > self._timeout_seconds

    def _is_end_phrase(self, text: str) -> bool:
        stripped = text.strip(" .,!?:;-—")
        for phrase in self._end_phrases:
            if stripped == phrase:
                return True
            if not stripped.startswith(phrase):
                continue
            remainder = stripped[len(phrase) :]
            if remainder and remainder[0] in " \t.,!?:;-—":
                return True
        return False

    @staticmethod
    def _normalize(text: str) -> str:
        normalized = unicodedata.normalize("NFKC", text).casefold().strip()
        return " ".join(normalized.split())
