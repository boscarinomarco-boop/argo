from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SETTINGS_DIRECTORY = Path.home() / ".config" / "argo"
SETTINGS_PATH = SETTINGS_DIRECTORY / "settings.toml"

_DEFAULT_SETTINGS = """# ARGO settings
# This file is loaded automatically whenever ARGO starts.

[voice]
input_device = ":2"
silence_duration = 0.8
max_utterance = 30.0
language = "it"
whisper_model = "small"
whisper_prompt = "Conversazione in italiano con un assistente chiamato ARGO."

tts_backend = "auto"
tts_voice = "im_nicola"
tts_speed = 1.1
tts_model = "mlx-community/Kokoro-82M-8bit"
tts_language = "i"
tts_fallback_to_say = true

interruptible = true
voice_barge_in = false
barge_in_threshold_db = -24
barge_in_min_speech = 0.30
barge_in_grace_period = 0.80
always_on = false
wake_word = "argo"
wake_acknowledgement = true
conversation_session = true
conversation_timeout = 20.0
conversation_max_followups = 6
conversation_end_phrases = ["grazie", "basta", "stop", "a dopo"]

[ollama]
host = "http://localhost:11434"
model = "llama3.2:3b"
keep_alive = "30m"
warmup = true

[prompt]
max_history_messages = 24
max_memories = 12
max_documents = 3
knowledge_minimum_score = 0.45
knowledge_score_window = 0.08
knowledge_max_characters = 2400
knowledge_skip_conversational = true

[storage]
database_path = "~/.argo/argo.db"
"""


def ensure_settings_file() -> Path:
    """Create the user-editable settings file when it does not exist."""

    SETTINGS_DIRECTORY.mkdir(parents=True, exist_ok=True)

    if not SETTINGS_PATH.exists():
        SETTINGS_PATH.write_text(
            _DEFAULT_SETTINGS,
            encoding="utf-8",
        )

    return SETTINGS_PATH


def _load_toml() -> dict[str, Any]:
    path = ensure_settings_file()

    try:
        with path.open("rb") as stream:
            data = tomllib.load(stream)

    except tomllib.TOMLDecodeError as error:
        raise RuntimeError(f"File settings ARGO non valido: {path}: {error}") from error

    if not isinstance(data, dict):
        return {}

    return data


def _section(
    data: dict[str, Any],
    name: str,
) -> dict[str, Any]:
    value = data.get(name, {})

    return value if isinstance(value, dict) else {}


_FILE_SETTINGS = _load_toml()

_VOICE = _section(
    _FILE_SETTINGS,
    "voice",
)

_OLLAMA = _section(
    _FILE_SETTINGS,
    "ollama",
)

_PROMPT = _section(
    _FILE_SETTINGS,
    "prompt",
)

_STORAGE = _section(
    _FILE_SETTINGS,
    "storage",
)


class Settings(BaseSettings):
    """ARGO runtime settings.

    Environment variables use the ARGO_ prefix and override settings.toml.
    Command-line options override both.
    """

    model_config = SettingsConfigDict(
        env_prefix="ARGO_",
        extra="ignore",
    )

    ollama_host: str = Field(
        default=str(
            _OLLAMA.get(
                "host",
                "http://localhost:11434",
            )
        ),
    )

    ollama_model: str = Field(
        default=str(
            _OLLAMA.get(
                "model",
                "llama3.2:3b",
            )
        ),
    )

    ollama_keep_alive: str = Field(
        default=str(
            _OLLAMA.get(
                "keep_alive",
                "30m",
            )
        ),
    )

    ollama_warmup: bool = Field(
        default=bool(
            _OLLAMA.get(
                "warmup",
                True,
            )
        ),
    )

    prompt_max_history_messages: int = Field(
        default=int(
            _PROMPT.get(
                "max_history_messages",
                24,
            )
        ),
        ge=0,
    )

    prompt_max_memories: int = Field(
        default=int(
            _PROMPT.get(
                "max_memories",
                12,
            )
        ),
        ge=0,
    )

    prompt_max_documents: int = Field(
        default=int(
            _PROMPT.get(
                "max_documents",
                3,
            )
        ),
        ge=0,
    )

    prompt_knowledge_minimum_score: float = Field(
        default=float(
            _PROMPT.get(
                "knowledge_minimum_score",
                0.45,
            )
        ),
        ge=0.0,
        le=1.0,
    )

    prompt_knowledge_score_window: float = Field(
        default=float(
            _PROMPT.get(
                "knowledge_score_window",
                0.08,
            )
        ),
        ge=0.0,
        le=1.0,
    )

    prompt_knowledge_max_characters: int = Field(
        default=int(
            _PROMPT.get(
                "knowledge_max_characters",
                2400,
            )
        ),
        ge=0,
    )

    prompt_knowledge_skip_conversational: bool = Field(
        default=bool(
            _PROMPT.get(
                "knowledge_skip_conversational",
                True,
            )
        ),
    )

    database_path: Path = Field(
        default=Path(
            os.path.expanduser(
                str(
                    _STORAGE.get(
                        "database_path",
                        "~/.argo/argo.db",
                    )
                )
            )
        ),
    )

    voice_input_device: str = Field(
        default=str(
            _VOICE.get(
                "input_device",
                ":2",
            )
        ),
    )

    voice_silence_duration: float = Field(
        default=float(
            _VOICE.get(
                "silence_duration",
                0.8,
            )
        ),
        gt=0,
    )

    voice_max_utterance: float = Field(
        default=float(
            _VOICE.get(
                "max_utterance",
                30.0,
            )
        ),
        gt=0,
    )

    voice_language: str = Field(
        default=str(
            _VOICE.get(
                "language",
                "it",
            )
        ),
    )

    voice_whisper_model: str = Field(
        default=str(
            _VOICE.get(
                "whisper_model",
                "small",
            )
        ),
    )

    voice_whisper_prompt: str = Field(
        default=str(
            _VOICE.get(
                "whisper_prompt",
                "Conversazione in italiano con un assistente chiamato ARGO.",
            )
        ),
    )

    voice_tts_backend: str = Field(
        default=str(
            _VOICE.get(
                "tts_backend",
                "auto",
            )
        ),
    )

    voice_tts_voice: str = Field(
        default=str(
            _VOICE.get(
                "tts_voice",
                "im_nicola",
            )
        ),
    )

    voice_tts_speed: float = Field(
        default=float(
            _VOICE.get(
                "tts_speed",
                1.1,
            )
        ),
        gt=0.25,
        le=3.0,
    )

    voice_tts_model: str = Field(
        default=str(
            _VOICE.get(
                "tts_model",
                "mlx-community/Kokoro-82M-8bit",
            )
        ),
    )

    voice_tts_language: str = Field(
        default=str(
            _VOICE.get(
                "tts_language",
                "i",
            )
        ),
    )

    voice_tts_fallback_to_say: bool = Field(
        default=bool(
            _VOICE.get(
                "tts_fallback_to_say",
                True,
            )
        ),
    )

    # Legacy Qwen settings remain temporarily available while the CLI is
    # migrated to Kokoro. They are removed once main.py no longer references
    # the old neural TTS backend.
    voice_tts_executable: str = Field(
        default=str(
            _VOICE.get(
                "tts_executable",
                "qwen_tts",
            )
        ),
    )

    voice_tts_model_path: Path = Field(
        default=Path(
            os.path.expanduser(
                str(
                    _VOICE.get(
                        "tts_model_path",
                        "~/.local/share/argo/models/qwen3-tts-0.6b",
                    )
                )
            )
        ),
    )

    voice_tts_server_port: int = Field(
        default=int(
            _VOICE.get(
                "tts_server_port",
                8791,
            )
        ),
        ge=1024,
        le=65535,
    )

    voice_tts_speaker: str = Field(
        default=str(
            _VOICE.get(
                "tts_speaker",
                "ryan",
            )
        ),
    )

    voice_tts_instruct: str = Field(
        default=str(
            _VOICE.get(
                "tts_instruct",
                "",
            )
        ),
    )

    voice_interruptible: bool = Field(
        default=bool(
            _VOICE.get(
                "interruptible",
                True,
            )
        ),
    )

    voice_barge_in: bool = Field(
        default=bool(
            _VOICE.get(
                "voice_barge_in",
                False,
            )
        ),
    )

    voice_barge_in_threshold_db: int = Field(
        default=int(
            _VOICE.get(
                "barge_in_threshold_db",
                -24,
            )
        ),
        ge=-80,
        le=0,
    )

    voice_barge_in_min_speech: float = Field(
        default=float(
            _VOICE.get(
                "barge_in_min_speech",
                0.30,
            )
        ),
        gt=0,
        le=2.0,
    )

    voice_barge_in_grace_period: float = Field(
        default=float(
            _VOICE.get(
                "barge_in_grace_period",
                0.80,
            )
        ),
        ge=0,
        le=5.0,
    )

    voice_always_on: bool = Field(
        default=bool(
            _VOICE.get(
                "always_on",
                False,
            )
        ),
    )

    voice_wake_word: str = Field(
        default=str(
            _VOICE.get(
                "wake_word",
                "argo",
            )
        ),
        min_length=1,
    )

    voice_wake_acknowledgement: bool = Field(
        default=bool(
            _VOICE.get(
                "wake_acknowledgement",
                True,
            )
        ),
    )

    voice_conversation_session: bool = Field(
        default=bool(
            _VOICE.get(
                "conversation_session",
                True,
            )
        ),
    )

    voice_conversation_timeout: float = Field(
        default=float(
            _VOICE.get(
                "conversation_timeout",
                20.0,
            )
        ),
        gt=0,
        le=300.0,
    )

    voice_conversation_max_followups: int = Field(
        default=int(
            _VOICE.get(
                "conversation_max_followups",
                6,
            )
        ),
        ge=0,
        le=100,
    )

    voice_conversation_end_phrases: tuple[str, ...] = Field(
        default=tuple(
            str(item)
            for item in _VOICE.get(
                "conversation_end_phrases",
                [
                    "grazie",
                    "basta",
                    "stop",
                    "a dopo",
                ],
            )
        ),
    )


settings = Settings()
