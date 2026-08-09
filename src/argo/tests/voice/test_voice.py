from pathlib import Path

import pytest

from argo.voice.service import VoiceService


class FakeRecorder:
    def record(self, destination: Path) -> None:
        destination.write_bytes(b"audio")


class FakeTranscriber:
    def transcribe(self, audio_path: Path) -> str:
        assert audio_path.read_bytes() == b"audio"
        return "ciao argo"


class FakeSpeaker:
    def __init__(self) -> None:
        self.spoken: list[str] = []

    def speak(self, text: str) -> None:
        self.spoken.append(text)


def test_listen_coordinates_recording_and_transcription(tmp_path: Path) -> None:
    service = VoiceService(FakeRecorder(), FakeTranscriber(), FakeSpeaker())
    assert service.listen(tmp_path / "input.wav") == "ciao argo"


def test_speak_normalizes_text() -> None:
    speaker = FakeSpeaker()
    service = VoiceService(FakeRecorder(), FakeTranscriber(), speaker)
    service.speak("  risposta  ")
    assert speaker.spoken == ["risposta"]


def test_speak_rejects_empty_text() -> None:
    service = VoiceService(FakeRecorder(), FakeTranscriber(), FakeSpeaker())
    with pytest.raises(ValueError):
        service.speak("   ")


def test_listen_with_timings_returns_phase_durations(tmp_path: Path) -> None:
    service = VoiceService(FakeRecorder(), FakeTranscriber(), FakeSpeaker())
    result = service.listen_with_timings(tmp_path / "timed.wav")
    assert result.text == "ciao argo"
    assert result.recording_seconds >= 0
    assert result.transcription_seconds >= 0


class LifecycleTranscriber(FakeTranscriber):
    def __init__(self) -> None:
        self.starts = 0
        self.closes = 0

    def start(self) -> None:
        self.starts += 1

    def close(self) -> None:
        self.closes += 1


def test_voice_service_starts_long_lived_backend_once(tmp_path: Path) -> None:
    transcriber = LifecycleTranscriber()
    service = VoiceService(FakeRecorder(), transcriber, FakeSpeaker())

    service.listen(tmp_path / "first.wav")
    service.listen(tmp_path / "second.wav")
    service.close()

    assert transcriber.starts == 1
    assert transcriber.closes == 1


def test_listen_timings_total_is_sum(tmp_path: Path) -> None:
    service = VoiceService(FakeRecorder(), FakeTranscriber(), FakeSpeaker())
    result = service.listen_with_timings(tmp_path / "sum.wav")
    assert result.timings.total_seconds == pytest.approx(
        result.recording_seconds + result.transcription_seconds
    )


class StoppableSpeaker(FakeSpeaker):
    def __init__(self) -> None:
        super().__init__()
        self.stops = 0

    def stop(self) -> None:
        self.stops += 1


def test_stop_speaking_delegates_to_backend() -> None:
    speaker = StoppableSpeaker()
    service = VoiceService(FakeRecorder(), FakeTranscriber(), speaker)
    service.stop_speaking()
    assert speaker.stops == 1


class DrainableSpeaker(FakeSpeaker):
    def __init__(self) -> None:
        super().__init__()
        self.drains = 0

    def drain(self) -> None:
        self.drains += 1


def test_drain_speaking_delegates_to_backend() -> None:
    speaker = DrainableSpeaker()
    service = VoiceService(FakeRecorder(), FakeTranscriber(), speaker)
    service.drain_speaking()
    assert speaker.drains == 1
