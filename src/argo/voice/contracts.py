from __future__ import annotations

from pathlib import Path
from typing import Protocol


class VoiceLifecycle(Protocol):
    """Optional lifecycle hooks for long-lived voice backends."""

    def start(self) -> None: ...

    def close(self) -> None: ...


class Recorder(Protocol):
    def record(self, destination: Path) -> None: ...


class Transcriber(Protocol):
    def transcribe(self, audio_path: Path) -> str: ...


class Speaker(Protocol):
    def speak(self, text: str) -> None: ...
