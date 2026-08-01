from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VoiceInputTimings:
    recording_seconds: float
    transcription_seconds: float

    @property
    def total_seconds(self) -> float:
        return self.recording_seconds + self.transcription_seconds


@dataclass(frozen=True, slots=True)
class VoiceTurnTimings:
    recording_seconds: float = 0.0
    transcription_seconds: float = 0.0
    llm_first_token_seconds: float | None = None
    llm_first_sentence_seconds: float | None = None
    first_audio_seconds: float | None = None
    llm_total_seconds: float = 0.0
    speech_duration_seconds: float = 0.0
    post_input_seconds: float = 0.0

    @property
    def input_seconds(self) -> float:
        return self.recording_seconds + self.transcription_seconds

    @property
    def total_seconds(self) -> float:
        return self.input_seconds + self.post_input_seconds
