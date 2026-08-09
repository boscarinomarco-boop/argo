from __future__ import annotations

import importlib
import threading
from dataclasses import dataclass, field
from typing import Any

from argo.voice.errors import VoiceDependencyError, VoiceError


@dataclass(slots=True)
class KokoroSpeaker:
    """Lightweight local Kokoro TTS backend optimized for Apple Silicon."""

    model_id: str = "mlx-community/Kokoro-82M-8bit"
    voice: str = "im_nicola"
    language: str = "i"
    speed: float = 1.1
    sample_rate: int = 24_000
    warmup_text: str = "Ciao."

    _model: Any = field(default=None, init=False, repr=False)
    _stream: Any = field(default=None, init=False, repr=False)
    _numpy: Any = field(default=None, init=False, repr=False)
    _sounddevice: Any = field(default=None, init=False, repr=False)

    _lock: threading.RLock = field(
        default_factory=threading.RLock,
        init=False,
        repr=False,
    )
    _cancelled: threading.Event = field(
        default_factory=threading.Event,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        if self.speed <= 0:
            raise ValueError("La velocità Kokoro deve essere positiva.")

        if self.sample_rate <= 0:
            raise ValueError("Il sample rate Kokoro deve essere positivo.")

        if not self.model_id.strip():
            raise ValueError("Il modello Kokoro non può essere vuoto.")

        if not self.voice.strip():
            raise ValueError("La voce Kokoro non può essere vuota.")

        if not self.language.strip():
            raise ValueError("La lingua Kokoro non può essere vuota.")

    def start(self) -> None:
        """Load Kokoro once, warm it up and open the persistent audio stream."""

        with self._lock:
            if self._model is not None:
                self._ensure_stream()
                return

            numpy, sounddevice, load_model = self._load_dependencies()

            try:
                model = load_model(self.model_id)
            except Exception as error:
                raise VoiceError(
                    f"Impossibile caricare il modello Kokoro {self.model_id!r}: {error}"
                ) from error

            self._numpy = numpy
            self._sounddevice = sounddevice
            self._model = model

            try:
                self._warm_up()
                self._ensure_stream()
            except Exception:
                self._close_stream()
                self._model = None
                self._numpy = None
                self._sounddevice = None
                raise

    def speak(self, text: str) -> None:
        """Generate and play one speech segment synchronously."""

        normalized = text.strip()
        if not normalized:
            return

        self.start()
        self._cancelled.clear()

        model = self._model
        numpy = self._numpy

        if model is None or numpy is None:
            raise VoiceError("Kokoro non è stato inizializzato correttamente.")

        try:
            generator = model.generate(
                text=normalized,
                voice=self.voice,
                speed=self.speed,
                lang_code=self.language,
            )

            produced_audio = False

            for result in generator:
                if self._cancelled.is_set():
                    return

                audio = numpy.asarray(
                    result.audio,
                    dtype=numpy.float32,
                ).reshape(-1)

                if not audio.size:
                    continue

                produced_audio = True

                audio = numpy.clip(
                    audio,
                    -1.0,
                    1.0,
                ).reshape(-1, 1)

                stream = self._get_stream()

                try:
                    stream.write(audio)
                except Exception as error:
                    if self._cancelled.is_set():
                        return

                    raise VoiceError(f"Riproduzione audio Kokoro fallita: {error}") from error

            if not produced_audio and not self._cancelled.is_set():
                raise VoiceError("Kokoro non ha prodotto audio.")

        except VoiceError:
            raise
        except Exception as error:
            if self._cancelled.is_set():
                return

            raise VoiceError(f"Sintesi vocale Kokoro fallita: {error}") from error

    def stop(self) -> None:
        """Immediately interrupt active playback while keeping the model loaded."""

        self._cancelled.set()

        with self._lock:
            stream = self._stream
            self._stream = None

        if stream is None:
            return

        try:
            abort = getattr(stream, "abort", None)

            if callable(abort):
                abort()

        except Exception:
            pass

        try:
            stream.close()
        except Exception:
            pass

    def close(self) -> None:
        """Release audio resources and unload the model."""

        self.stop()

        with self._lock:
            self._model = None
            self._numpy = None
            self._sounddevice = None

    def _warm_up(self) -> None:
        model = self._model
        numpy = self._numpy

        if model is None or numpy is None:
            raise VoiceError("Kokoro non è disponibile per il warm-up.")

        try:
            for result in model.generate(
                text=self.warmup_text,
                voice=self.voice,
                speed=self.speed,
                lang_code=self.language,
            ):
                numpy.asarray(
                    result.audio,
                    dtype=numpy.float32,
                )

        except Exception as error:
            raise VoiceError(f"Warm-up Kokoro fallito: {error}") from error

    def _ensure_stream(self) -> None:
        if self._stream is not None:
            active = getattr(self._stream, "active", False)

            if active:
                return

            self._close_stream()

        sounddevice = self._sounddevice

        if sounddevice is None:
            raise VoiceError("sounddevice non inizializzato.")

        try:
            stream = sounddevice.OutputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=0,
                latency="low",
            )

            stream.start()

        except Exception as error:
            raise VoiceError(f"Impossibile aprire l'output audio Kokoro: {error}") from error

        self._stream = stream

    def _get_stream(self) -> Any:
        with self._lock:
            self._ensure_stream()

            if self._stream is None:
                raise VoiceError("Stream audio Kokoro non disponibile.")

            return self._stream

    def _close_stream(self) -> None:
        stream = self._stream
        self._stream = None

        if stream is None:
            return

        try:
            stop = getattr(stream, "stop", None)

            if callable(stop):
                stop()

        except Exception:
            pass

        try:
            stream.close()
        except Exception:
            pass

    @staticmethod
    def _load_dependencies() -> tuple[Any, Any, Any]:
        try:
            numpy = importlib.import_module("numpy")
            sounddevice = importlib.import_module("sounddevice")

            mlx_utils = importlib.import_module("mlx_audio.tts.utils")

        except ImportError as error:
            raise VoiceDependencyError(
                "Dipendenze Kokoro mancanti. "
                "Servono mlx-audio, misaki, phonemizer-fork, "
                "espeakng-loader e sounddevice."
            ) from error

        load_model = getattr(
            mlx_utils,
            "load_model",
            None,
        )

        if not callable(load_model):
            raise VoiceDependencyError("mlx_audio.tts.utils.load_model non disponibile.")

        return numpy, sounddevice, load_model
