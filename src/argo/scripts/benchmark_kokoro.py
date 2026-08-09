from __future__ import annotations

import argparse
import queue
import threading
import time
from typing import Any

import numpy as np
import sounddevice as sd
from mlx_audio.tts.utils import load_model

SAMPLE_RATE = 24_000

TEST_SEGMENTS = (
    "Certo Marco.",
    "Ho controllato la situazione.",
    "Secondo me ci sono due possibilità.",
    "La prima è più veloce, mentre la seconda offre un risultato migliore.",
    "Se vuoi, possiamo partire dalla prima.",
)


def normalize_audio(audio: Any) -> np.ndarray:
    """Convert generated audio to mono float32 PCM."""
    normalized = np.asarray(
        audio,
        dtype=np.float32,
    ).reshape(-1)

    return np.clip(
        normalized,
        -1.0,
        1.0,
    )


class PersistentAudioPlayer:
    """Persistent CoreAudio/PortAudio output stream."""

    def __init__(
        self,
        sample_rate: int = SAMPLE_RATE,
        blocksize: int = 0,
    ) -> None:
        self._sample_rate = sample_rate
        self._blocksize = blocksize
        self._stream: sd.OutputStream | None = None

    def start(self) -> None:
        if self._stream is not None:
            return

        self._stream = sd.OutputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self._blocksize,
            latency="low",
        )

        self._stream.start()

    def write(self, audio: np.ndarray) -> None:
        stream = self._stream

        if stream is None:
            raise RuntimeError("Audio player non avviato.")

        if not stream.active:
            raise RuntimeError("Audio stream non attivo.")

        frames = np.asarray(
            audio,
            dtype=np.float32,
        ).reshape(-1, 1)

        stream.write(frames)

    def close(self) -> None:
        stream = self._stream

        if stream is None:
            return

        try:
            stream.stop()
        finally:
            stream.close()
            self._stream = None


class KokoroRealtimeTest:
    """Generate Kokoro segments while a persistent audio stream plays them."""

    def __init__(
        self,
        model: Any,
        voice: str,
    ) -> None:
        self._model = model
        self._voice = voice

        self._queue: queue.Queue[np.ndarray | None] = (
            queue.Queue()
        )

        self._player = PersistentAudioPlayer()

        self._thread: threading.Thread | None = None
        self._playback_error: BaseException | None = None

        self._first_playback_at: float | None = None
        self._playback_started = threading.Event()

    def warm_up(self) -> None:
        print("Warm-up Kokoro...")

        started_at = time.perf_counter()

        for result in self._model.generate(
            text="Ciao.",
            voice=self._voice,
            speed=1.0,
            lang_code="i",
        ):
            normalize_audio(result.audio)

        elapsed = time.perf_counter() - started_at

        print(
            f"Warm-up completato: {elapsed:.3f}s"
        )

    def start(self) -> None:
        self._player.start()

        self._thread = threading.Thread(
            target=self._playback_worker,
            daemon=True,
        )

        self._thread.start()

    def speak(self, text: str) -> None:
        self._raise_if_playback_failed()

        started_at = time.perf_counter()

        first_chunk_at: float | None = None
        total_samples = 0

        print()
        print(f'TTS: "{text}"')

        for result in self._model.generate(
            text=text,
            voice=self._voice,
            speed=1.0,
            lang_code="i",
        ):
            audio = normalize_audio(
                result.audio
            )

            if not audio.size:
                continue

            if first_chunk_at is None:
                first_chunk_at = (
                    time.perf_counter()
                )

            total_samples += audio.size

            self._queue.put(audio)

        finished_at = time.perf_counter()

        if first_chunk_at is None:
            raise RuntimeError(
                "Kokoro non ha prodotto audio."
            )

        first_chunk = (
            first_chunk_at - started_at
        )

        generation = (
            finished_at - started_at
        )

        audio_seconds = (
            total_samples / SAMPLE_RATE
        )

        rtf = (
            generation / audio_seconds
            if audio_seconds > 0
            else float("inf")
        )

        print(
            f"    first chunk : "
            f"{first_chunk:.3f}s"
        )

        print(
            f"    generation  : "
            f"{generation:.3f}s"
        )

        print(
            f"    audio       : "
            f"{audio_seconds:.3f}s"
        )

        print(
            f"    RTF         : "
            f"{rtf:.3f}"
        )

        self._raise_if_playback_failed()

    def wait(self) -> None:
        while self._queue.unfinished_tasks:
            self._raise_if_playback_failed()
            time.sleep(0.05)

        self._raise_if_playback_failed()

    def close(self) -> None:
        if self._thread is not None:
            self._queue.put(None)

            self._thread.join(
                timeout=30
            )

            if self._thread.is_alive():
                raise RuntimeError(
                    "Il thread audio "
                    "non si è arrestato."
                )

            self._thread = None

        self._player.close()

        self._raise_if_playback_failed()

    def _playback_worker(self) -> None:
        while True:
            item = self._queue.get()

            try:
                if item is None:
                    return

                if not self._playback_started.is_set():
                    self._first_playback_at = (
                        time.perf_counter()
                    )

                    self._playback_started.set()

                self._player.write(item)

            except BaseException as error:
                self._playback_error = error
                self._discard_pending()
                return

            finally:
                self._queue.task_done()

    def _discard_pending(self) -> None:
        while True:
            try:
                self._queue.get_nowait()

            except queue.Empty:
                return

            else:
                self._queue.task_done()

    def _raise_if_playback_failed(
        self,
    ) -> None:
        if self._playback_error is None:
            return

        error = self._playback_error
        self._playback_error = None

        raise RuntimeError(
            f"Playback audio fallito: "
            f"{error}"
        ) from error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "ARGO v0.25 Kokoro "
            "real-time CoreAudio test."
        )
    )

    parser.add_argument(
        "--model",
        default=(
            "mlx-community/"
            "Kokoro-82M-8bit"
        ),
    )

    parser.add_argument(
        "--voice",
        default="im_nicola",
        choices=(
            "im_nicola",
            "if_sara",
        ),
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print(
        "ARGO v0.25 — "
        "Kokoro real-time playback test"
    )

    print(
        f"Model: {args.model}"
    )

    print(
        f"Voice: {args.voice}"
    )

    print()

    print("Caricamento modello...")

    started_at = time.perf_counter()

    model = load_model(
        args.model
    )

    model_load = (
        time.perf_counter()
        - started_at
    )

    print(
        f"Model load: "
        f"{model_load:.3f}s"
    )

    print()

    test = KokoroRealtimeTest(
        model=model,
        voice=args.voice,
    )

    test.warm_up()

    print()
    print("=" * 72)
    print(
        "REAL-TIME CORE AUDIO TEST"
    )
    print("=" * 72)

    print()
    print(
        "Ascolta soprattutto:"
    )
    print(
        "- inizio di ogni frase"
    )
    print(
        "- pause tra segmenti"
    )
    print(
        "- eventuali click"
    )
    print(
        "- micro-skip"
    )
    print(
        "- ritmo complessivo"
    )
    print()

    test.start()

    try:
        for segment in TEST_SEGMENTS:
            test.speak(segment)

        test.wait()

    finally:
        test.close()

    print()
    print("=" * 72)
    print("TEST COMPLETATO")
    print("=" * 72)

    print()
    print(
        "Se hai sentito tutte "
        "e cinque le frasi senza:"
    )

    print("- inizi troncati")
    print("- micro-skip")
    print("- click")
    print("- pause anomale")

    print()
    print(
        "Kokoro + playback "
        "persistente ha superato il test."
    )


if __name__ == "__main__":
    main()