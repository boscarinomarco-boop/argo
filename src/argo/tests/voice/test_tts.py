from __future__ import annotations

import pytest

from argo.voice.backends import FallbackSpeaker, MacOSSpeaker
from argo.voice.kokoro import KokoroSpeaker
from argo.voice.tts import build_speaker


def test_build_say_speaker() -> None:
    speaker = build_speaker(
        "say",
        kokoro_model="mlx-community/Kokoro-82M-8bit",
        kokoro_voice="im_nicola",
        kokoro_language="i",
        kokoro_speed=1.1,
        fallback_to_say=True,
    )

    assert isinstance(speaker, MacOSSpeaker)


def test_build_kokoro_speaker_without_fallback() -> None:
    speaker = build_speaker(
        "kokoro",
        kokoro_model="mlx-community/Kokoro-82M-8bit",
        kokoro_voice="im_nicola",
        kokoro_language="i",
        kokoro_speed=1.1,
        fallback_to_say=False,
    )

    assert isinstance(speaker, KokoroSpeaker)
    assert speaker.model_id == "mlx-community/Kokoro-82M-8bit"
    assert speaker.voice == "im_nicola"
    assert speaker.language == "i"
    assert speaker.speed == pytest.approx(1.1)


def test_build_auto_speaker_uses_fallback_wrapper() -> None:
    speaker = build_speaker(
        "auto",
        kokoro_model="mlx-community/Kokoro-82M-8bit",
        kokoro_voice="im_nicola",
        kokoro_language="i",
        kokoro_speed=1.1,
        fallback_to_say=True,
    )

    assert isinstance(speaker, FallbackSpeaker)
    assert isinstance(speaker.primary, KokoroSpeaker)
    assert isinstance(speaker.fallback, MacOSSpeaker)


def test_build_kokoro_with_fallback_uses_wrapper() -> None:
    speaker = build_speaker(
        "kokoro",
        kokoro_model="mlx-community/Kokoro-82M-8bit",
        kokoro_voice="if_sara",
        kokoro_language="i",
        kokoro_speed=1.2,
        fallback_to_say=True,
    )

    assert isinstance(speaker, FallbackSpeaker)
    assert isinstance(speaker.primary, KokoroSpeaker)

    primary = speaker.primary
    assert isinstance(primary, KokoroSpeaker)

    assert primary.voice == "if_sara"
    assert primary.speed == pytest.approx(1.2)


@pytest.mark.parametrize(
    "backend",
    (
        "",
        "qwen",
        "qwen3tts",
        "piper",
        "unknown",
    ),
)
def test_build_speaker_rejects_unknown_backend(
    backend: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="auto, kokoro, say",
    ):
        build_speaker(
            backend,
            kokoro_model="mlx-community/Kokoro-82M-8bit",
            kokoro_voice="im_nicola",
            kokoro_language="i",
            kokoro_speed=1.1,
            fallback_to_say=True,
        )
