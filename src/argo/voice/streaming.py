from __future__ import annotations

import queue
import re
import select
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(slots=True)
class SentenceSegmenter:
    """Turn incremental LLM text into speakable sentence-sized segments."""

    max_chars: int = 220
    _buffer: str = field(default="", init=False, repr=False)

    def feed(self, chunk: str) -> list[str]:
        if not chunk:
            return []
        self._buffer += chunk
        segments: list[str] = []

        while True:
            boundary = self._sentence_boundary(self._buffer)
            if boundary is None and len(self._buffer) > self.max_chars:
                boundary = self._soft_boundary(self._buffer)
            if boundary is None:
                break
            segment = self._buffer[:boundary].strip()
            self._buffer = self._buffer[boundary:].lstrip()
            if segment:
                segments.append(segment)

        return segments

    def flush(self) -> str | None:
        segment = self._buffer.strip()
        self._buffer = ""
        return segment or None

    @staticmethod
    def _sentence_boundary(text: str) -> int | None:
        for index, character in enumerate(text):
            if character not in ".!?…":
                continue
            cursor = index + 1
            while cursor < len(text) and text[cursor] in '"”’)]}':
                cursor += 1
            if cursor == len(text) or text[cursor].isspace():
                return cursor
        return None

    def _soft_boundary(self, text: str) -> int:
        candidate = text.rfind(" ", 0, self.max_chars + 1)
        if candidate >= max(40, self.max_chars // 2):
            return candidate
        return min(len(text), self.max_chars)


class SpeechQueueError(RuntimeError):
    """Raised when asynchronous speech synthesis fails."""


class SpeechQueue:
    """Speak queued text sequentially without blocking LLM generation."""

    def __init__(
        self,
        speak: Callable[[str], None],
        stop_speaking: Callable[[], None] | None = None,
        on_first_start: Callable[[], None] | None = None,
    ) -> None:
        self._speak = speak
        self._stop_speaking = stop_speaking
        self._on_first_start = on_first_start
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._first_started_at: float | None = None
        self._first_started = threading.Event()
        self._cancelled = threading.Event()
        self._error: BaseException | None = None

    @property
    def first_started_at(self) -> float | None:
        return self._first_started_at

    @property
    def cancelled(self) -> bool:
        return self._cancelled.is_set()

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def enqueue(self, text: str) -> None:
        normalized = text.strip()
        if not normalized or self._cancelled.is_set():
            return
        self.start()
        self._raise_if_failed()
        self._queue.put(normalized)

    def cancel(self) -> None:
        """Stop current speech and discard queued segments."""

        self._cancelled.set()
        if self._stop_speaking is not None:
            self._stop_speaking()
        self._discard_pending()

    def wait(self) -> None:
        self._queue.join()
        self._raise_if_failed()

    def close(self) -> None:
        if self._thread is None:
            return
        self._queue.put(None)
        self._queue.join()
        self._thread.join(timeout=5)
        self._thread = None
        self._raise_if_failed()

    def _discard_pending(self) -> None:
        while True:
            try:
                item = self._queue.get_nowait()
            except queue.Empty:
                return
            else:
                self._queue.task_done()
                if item is None:
                    self._queue.put(None)
                    return

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if item is None:
                    return
                if self._cancelled.is_set():
                    continue
                if self._first_started_at is None:
                    self._first_started_at = time.perf_counter()
                    self._first_started.set()
                    if self._on_first_start is not None:
                        self._on_first_start()
                self._speak(item)
            except BaseException as error:
                self._error = error
            finally:
                self._queue.task_done()

    def _raise_if_failed(self) -> None:
        if self._error is None:
            return
        error = self._error
        self._error = None
        raise SpeechQueueError(str(error)) from error


class VoiceBargeInController:
    """Own the lifecycle of the automatic voice barge-in monitor."""

    def __init__(
        self,
        input_device: str,
        *,
        enabled: bool,
        threshold_db: int = -24,
        min_speech_seconds: float = 0.30,
        grace_period_seconds: float = 0.80,
    ) -> None:
        self._input_device = input_device
        self._enabled = enabled
        self._threshold_db = threshold_db
        self._min_speech_seconds = min_speech_seconds
        self._grace_period_seconds = grace_period_seconds
        self._speech_queue: SpeechQueue | None = None
        self._monitor: VoiceBargeInMonitor | None = None

    def bind(self, speech_queue: SpeechQueue) -> None:
        """Bind the queue that should be cancelled on user speech."""
        self._speech_queue = speech_queue

    def start(self) -> None:
        """Start monitoring when speech actually begins."""
        if not self._enabled or self._monitor is not None:
            return
        if self._speech_queue is None:
            raise RuntimeError("Voice barge-in controller non associato a SpeechQueue")
        self._monitor = VoiceBargeInMonitor(
            input_device=self._input_device,
            on_interrupt=self._speech_queue.cancel,
            threshold_db=self._threshold_db,
            min_speech_seconds=self._min_speech_seconds,
            grace_period_seconds=self._grace_period_seconds,
        )
        self._monitor.start()

    def close(self) -> None:
        """Stop the active microphone monitor, if any."""
        if self._monitor is not None:
            self._monitor.close()
            self._monitor = None


class KeyboardBargeIn:
    """Watch stdin for Enter without blocking the voice loop."""

    def __init__(self, on_interrupt: Callable[[], None], poll_seconds: float = 0.1) -> None:
        self._on_interrupt = on_interrupt
        self._poll_seconds = poll_seconds
        self._stop = threading.Event()
        self._triggered = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def triggered(self) -> bool:
        return self._triggered.is_set()

    def start(self) -> None:
        if self._thread is not None or not sys.stdin.isatty():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=max(0.5, self._poll_seconds * 3))
            self._thread = None

    def _run(self) -> None:
        while not self._stop.is_set():
            readable, _, _ = select.select([sys.stdin], [], [], self._poll_seconds)
            if not readable:
                continue
            line = sys.stdin.readline()
            if line == "":
                return
            self._triggered.set()
            self._on_interrupt()
            return


class VoiceBargeInMonitor:
    """Experimental microphone barge-in monitor for headset/low-echo setups.

    The monitor listens for a sufficiently loud, sustained non-silent interval while
    ARGO is speaking. It intentionally requires an initial silence boundary before
    arming, which reduces immediate self-triggering when speaker audio leaks into
    the microphone. Keyboard interruption remains the safe fallback.
    """

    _SILENCE_START = re.compile(r"silence_start:\s*([0-9.]+)")
    _SILENCE_END = re.compile(r"silence_end:\s*([0-9.]+)")

    def __init__(
        self,
        input_device: str,
        on_interrupt: Callable[[], None],
        *,
        threshold_db: int = -24,
        min_speech_seconds: float = 0.30,
        grace_period_seconds: float = 0.80,
        executable: str = "ffmpeg",
        poll_seconds: float = 0.03,
    ) -> None:
        self._input_device = input_device
        self._on_interrupt = on_interrupt
        self._threshold_db = threshold_db
        self._min_speech_seconds = min_speech_seconds
        self._grace_period_seconds = grace_period_seconds
        self._executable = executable
        self._poll_seconds = poll_seconds
        self._stop = threading.Event()
        self._triggered = threading.Event()
        self._thread: threading.Thread | None = None
        self._process: subprocess.Popen[str] | None = None

    @property
    def triggered(self) -> bool:
        return self._triggered.is_set()

    def start(self) -> None:
        if self._thread is not None:
            return
        executable = shutil.which(self._executable)
        if executable is None:
            return
        self._thread = threading.Thread(
            target=self._run,
            args=(executable,),
            daemon=True,
        )
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        process = self._process
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=1)
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None
        self._process = None

    def _run(self, executable: str) -> None:
        command = [
            executable,
            "-hide_banner",
            "-loglevel",
            "info",
            "-f",
            "avfoundation",
            "-i",
            self._input_device,
            "-af",
            f"silencedetect=noise={self._threshold_db}dB:d=0.12",
            "-f",
            "null",
            "-",
        ]
        process = subprocess.Popen(
            command,
            stderr=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
        self._process = process
        stderr = process.stderr
        if stderr is None:
            raise RuntimeError("Impossibile leggere stderr dal processo FFmpeg.")

        started_at = time.monotonic()
        armed = False
        sound_started_at: float | None = None
        lines: queue.Queue[str] = queue.Queue()

        def read_stderr() -> None:
            for line in stderr:
                lines.put(line)

        reader = threading.Thread(target=read_stderr, daemon=True)
        reader.start()

        try:
            while not self._stop.is_set() and process.poll() is None:
                elapsed = time.monotonic() - started_at
                if (
                    armed
                    and sound_started_at is not None
                    and elapsed >= self._grace_period_seconds
                    and time.monotonic() - sound_started_at >= self._min_speech_seconds
                ):
                    self._triggered.set()
                    self._on_interrupt()
                    return

                try:
                    line = lines.get(timeout=self._poll_seconds)
                except queue.Empty:
                    continue

                if self._SILENCE_START.search(line) is not None:
                    armed = True
                    sound_started_at = None
                    continue

                if self._SILENCE_END.search(line) is not None and armed:
                    sound_started_at = time.monotonic()
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=1)
            reader.join(timeout=0.5)
            self._process = None
