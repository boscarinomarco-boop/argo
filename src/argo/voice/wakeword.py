from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class WakeWordMatch:
    """Result of matching a wake phrase inside a transcription."""

    matched: bool
    command: str = ""


class WakeWordGate:
    """Match a configurable wake phrase and extract the following command.

    This is intentionally text based: the existing VAD records an utterance and
    Whisper transcribes it. The gate then decides whether ARGO should wake up.
    A dedicated acoustic wake-word engine can replace this class later without
    changing the voice loop contract.
    """

    def __init__(self, wake_word: str = "argo") -> None:
        normalized = self._normalize(wake_word)
        if not normalized:
            raise ValueError("La wake word non può essere vuota.")
        self._wake_word = normalized
        escaped = re.escape(normalized)
        self._pattern = re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE)

    @property
    def wake_word(self) -> str:
        return self._wake_word

    def match(self, transcription: str) -> WakeWordMatch:
        normalized = self._normalize(transcription)
        match = self._pattern.search(normalized)
        if match is None:
            return WakeWordMatch(matched=False)

        command = normalized[match.end() :].strip(" ,.:;!?-—")
        return WakeWordMatch(matched=True, command=command)

    @staticmethod
    def _normalize(text: str) -> str:
        normalized = unicodedata.normalize("NFKC", text).casefold().strip()
        return " ".join(normalized.split())
