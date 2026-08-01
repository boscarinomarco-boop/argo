from pathlib import Path

import pytest

from argo.voice.backends import FFmpegVADRecorder


def test_vad_rejects_invalid_silence_duration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("argo.voice.backends.shutil.which", lambda _: "/usr/bin/ffmpeg")
    recorder = FFmpegVADRecorder(silence_duration=0)
    with pytest.raises(ValueError, match="durate VAD"):
        recorder.record(tmp_path / "input.wav")


def test_vad_rejects_invalid_max_duration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("argo.voice.backends.shutil.which", lambda _: "/usr/bin/ffmpeg")
    recorder = FFmpegVADRecorder(max_duration=0)
    with pytest.raises(ValueError, match="durate VAD"):
        recorder.record(tmp_path / "input.wav")
