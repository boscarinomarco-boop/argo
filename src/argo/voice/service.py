from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Self

from argo.voice.contracts import Recorder, Speaker, Transcriber
from argo.voice.timings import VoiceInputTimings


@dataclass(frozen=True, slots=True)
class ListenResult:
    text: str
    timings: VoiceInputTimings

    @property
    def recording_seconds(self) -> float:
        return self.timings.recording_seconds

    @property
    def transcription_seconds(self) -> float:
        return self.timings.transcription_seconds


class VoiceService:
    """Coordinate voice input/output while keeping backend lifecycles isolated."""

    def __init__(self, recorder: Recorder, transcriber: Transcriber, speaker: Speaker) -> None:
        self._recorder = recorder
        self._transcriber = transcriber
        self._speaker = speaker
        self._started = False

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def start(self) -> None:
        if self._started:
            return
        self._call_lifecycle(self._recorder, "start")
        self._call_lifecycle(self._transcriber, "start")
        self._call_lifecycle(self._speaker, "start")
        self._started = True

    def close(self) -> None:
        if not self._started:
            return
        for backend in (self._speaker, self._transcriber, self._recorder):
            self._call_lifecycle(backend, "close")
        self._started = False

    def listen(self, destination: Path) -> str:
        return self.listen_with_timings(destination).text

    def listen_with_timings(self, destination: Path) -> ListenResult:
        self.start()

        recording_started = perf_counter()
        self._recorder.record(destination)
        recording_seconds = perf_counter() - recording_started

        transcription_started = perf_counter()
        text = self._transcriber.transcribe(destination)
        transcription_seconds = perf_counter() - transcription_started

        return ListenResult(
            text=text,
            timings=VoiceInputTimings(
                recording_seconds=recording_seconds,
                transcription_seconds=transcription_seconds,
            ),
        )

    def speak(self, text: str) -> None:
        self.start()
        normalized = text.strip()
        if not normalized:
            raise ValueError("Speech text cannot be empty.")
        self._speaker.speak(normalized)

    @property
    def last_playback_started_at(self) -> float | None:
        value = getattr(self._speaker, "last_playback_started_at", None)
        return value if isinstance(value, float) else None

    def drain_speaking(self) -> None:
        """Wait for buffered speech to finish when the backend supports it."""

        drain = getattr(self._speaker, "drain", None)
        if callable(drain):
            drain()

    def stop_speaking(self) -> None:
        """Stop active speech when the backend supports interruption."""

        stop = getattr(self._speaker, "stop", None)
        if callable(stop):
            stop()

    @staticmethod
    def _call_lifecycle(backend: object, method_name: str) -> None:
        method = getattr(backend, method_name, None)
        if callable(method):
            method()
