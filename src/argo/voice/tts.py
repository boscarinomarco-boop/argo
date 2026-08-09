from __future__ import annotations

from argo.voice.backends import FallbackSpeaker, MacOSSpeaker
from argo.voice.contracts import Speaker
from argo.voice.kokoro import KokoroSpeaker


def build_speaker(
    backend: str,
    *,
    kokoro_model: str,
    kokoro_voice: str,
    kokoro_language: str,
    kokoro_speed: float,
    fallback_to_say: bool,
    say_voice: str | None = None,
    say_rate: int | None = None,
) -> Speaker:
    """Build the configured ARGO TTS backend."""

    normalized = backend.strip().lower()

    say_speaker = MacOSSpeaker(
        voice=say_voice,
        rate=say_rate,
    )

    if normalized == "say":
        return say_speaker

    if normalized not in {"auto", "kokoro"}:
        raise ValueError("tts_backend deve essere uno tra: auto, kokoro, say")

    kokoro_speaker = KokoroSpeaker(
        model_id=kokoro_model,
        voice=kokoro_voice,
        language=kokoro_language,
        speed=kokoro_speed,
    )

    if normalized == "auto" or fallback_to_say:
        return FallbackSpeaker(
            primary=kokoro_speaker,
            fallback=say_speaker,
        )

    return kokoro_speaker
