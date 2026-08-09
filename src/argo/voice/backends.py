from __future__ import annotations

import json
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from http.client import HTTPResponse
from pathlib import Path

from argo.voice.contracts import Speaker
from argo.voice.errors import VoiceDependencyError, VoiceError


@dataclass(frozen=True, slots=True)
class FFmpegRecorder:
    executable: str = "ffmpeg"
    input_device: str = ":0"
    sample_rate: int = 16000

    def record(self, destination: Path) -> None:
        executable = shutil.which(self.executable)
        if executable is None:
            raise VoiceDependencyError("ffmpeg non trovato. Installalo con: brew install ffmpeg")

        destination.parent.mkdir(parents=True, exist_ok=True)
        command = [
            executable,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "avfoundation",
            "-i",
            self.input_device,
            "-ac",
            "1",
            "-ar",
            str(self.sample_rate),
            "-y",
            str(destination),
        ]
        process = subprocess.Popen(command, stdin=subprocess.PIPE)
        try:
            input("Registrazione attiva. Premi Invio per terminare... ")
            if process.stdin is not None:
                process.stdin.write(b"q\n")
                process.stdin.flush()
            return_code = process.wait(timeout=10)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            process.terminate()
            process.wait(timeout=5)
            raise VoiceError("Registrazione interrotta.") from None

        if return_code != 0 or not destination.exists():
            raise VoiceError(
                "Registrazione non riuscita. Verifica i permessi microfono e il device audio."
            )


@dataclass(frozen=True, slots=True)
class FFmpegVADRecorder:
    """Record until ffmpeg detects trailing silence after speech."""

    executable: str = "ffmpeg"
    input_device: str = ":0"
    sample_rate: int = 16000
    silence_threshold_db: int = -38
    silence_duration: float = 1.2
    max_duration: float = 30.0

    def record(self, destination: Path) -> None:
        executable = shutil.which(self.executable)
        if executable is None:
            raise VoiceDependencyError("ffmpeg non trovato. Installalo con: brew install ffmpeg")
        if self.silence_duration <= 0 or self.max_duration <= 0:
            raise ValueError("Le durate VAD devono essere positive.")

        destination.parent.mkdir(parents=True, exist_ok=True)
        command = [
            executable,
            "-hide_banner",
            "-loglevel",
            "info",
            "-f",
            "avfoundation",
            "-i",
            self.input_device,
            "-af",
            f"silencedetect=noise={self.silence_threshold_db}dB:d={self.silence_duration}",
            "-ac",
            "1",
            "-ar",
            str(self.sample_rate),
            "-t",
            str(self.max_duration),
            "-y",
            str(destination),
        ]
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        lines: queue.Queue[str] = queue.Queue()

        def read_stderr() -> None:
            assert process.stderr is not None
            for line in process.stderr:
                lines.put(line)

        reader = threading.Thread(target=read_stderr, daemon=True)
        reader.start()
        speech_detected = False
        started_at = time.monotonic()
        silence_start_pattern = re.compile(r"silence_start:\s*([0-9.]+)")
        silence_end_pattern = re.compile(r"silence_end:\s*([0-9.]+)")
        try:
            while process.poll() is None:
                if time.monotonic() - started_at >= self.max_duration:
                    break
                try:
                    line = lines.get(timeout=0.1)
                except queue.Empty:
                    continue
                silence_end_match = silence_end_pattern.search(line)
                if silence_end_match is not None:
                    speech_detected = True
                    continue

                silence_start_match = silence_start_pattern.search(line)
                if silence_start_match is None:
                    continue

                silence_started_at = float(silence_start_match.group(1))
                if speech_detected or silence_started_at > self.silence_duration:
                    speech_detected = True
                    break
        except KeyboardInterrupt:
            self._stop(process)
            raise VoiceError("Registrazione interrotta.") from None

        self._stop(process)
        reader.join(timeout=1)
        if not destination.exists() or destination.stat().st_size == 0:
            raise VoiceError(
                "Registrazione non riuscita. Verifica i permessi microfono e il device audio."
            )
        if not speech_detected:
            raise VoiceError("Non ho rilevato voce prima del timeout.")

    @staticmethod
    def _stop(process: subprocess.Popen[str]) -> None:
        if process.poll() is not None:
            return
        if process.stdin is not None:
            try:
                process.stdin.write("q\n")
                process.stdin.flush()
                process.wait(timeout=5)
                return
            except (BrokenPipeError, subprocess.TimeoutExpired):
                pass
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


@dataclass(slots=True)
class WhisperCppTranscriber:
    model_path: Path
    executable: str = "whisper-cli"
    language: str = "it"
    initial_prompt: str | None = None
    _resolved_executable: str | None = field(default=None, init=False, repr=False)

    def start(self) -> None:
        if self._resolved_executable is not None:
            return
        executable = shutil.which(self.executable)
        if executable is None:
            raise VoiceDependencyError(
                "whisper-cli non trovato. Installa whisper.cpp con: brew install whisper-cpp"
            )
        if not self.model_path.exists():
            raise VoiceDependencyError(f"Modello Whisper non trovato: {self.model_path}")
        self._resolved_executable = executable

    def close(self) -> None:
        self._resolved_executable = None

    def transcribe(self, audio_path: Path) -> str:
        self.start()
        assert self._resolved_executable is not None

        command = [
            self._resolved_executable,
            "-m",
            str(self.model_path),
            "-f",
            str(audio_path),
            "-l",
            self.language,
            "-oj",
            "-nt",
        ]
        if self.initial_prompt:
            command.extend(["--prompt", self.initial_prompt])

        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = result.stderr.strip() or "errore sconosciuto"
            raise VoiceError(f"Trascrizione fallita: {detail}")

        json_path = Path(f"{audio_path}.json")
        if not json_path.exists():
            raise VoiceError("whisper-cli non ha prodotto il file JSON atteso.")
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        finally:
            json_path.unlink(missing_ok=True)

        transcription = payload.get("transcription", [])
        text = " ".join(
            str(segment.get("text", "")).strip()
            for segment in transcription
            if isinstance(segment, dict)
        ).strip()
        if not text:
            raise VoiceError("Non ho rilevato parole comprensibili.")
        return text


@dataclass(slots=True)
class MacOSSpeaker:
    voice: str | None = None
    rate: int | None = None
    _process: subprocess.Popen[bytes] | None = field(default=None, init=False, repr=False)
    _last_playback_started_at: float | None = field(default=None, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def speak(self, text: str) -> None:
        executable = shutil.which("say")
        if executable is None:
            raise VoiceDependencyError("Il comando macOS 'say' non è disponibile.")
        command = [executable]
        if self.voice:
            command.extend(["-v", self.voice])
        if self.rate is not None:
            command.extend(["-r", str(self.rate)])
        command.append(text)

        process = subprocess.Popen(command)
        self._last_playback_started_at = time.perf_counter()
        with self._lock:
            self._process = process
        return_code = process.wait()
        with self._lock:
            if self._process is process:
                self._process = None

        # A terminated process means the user intentionally interrupted speech.
        if return_code not in (0, -15, -9):
            raise VoiceError("Sintesi vocale non riuscita.")

    @property
    def last_playback_started_at(self) -> float | None:
        return self._last_playback_started_at

    def stop(self) -> None:
        with self._lock:
            process = self._process
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=1)

    def close(self) -> None:
        self.stop()


@dataclass(slots=True)
class Qwen3TTSSpeaker:
    """Generate one complete neural WAV per assistant response and play it with afplay."""

    model_path: Path
    executable: str = "qwen_tts"
    speaker: str = "ryan"
    language: str = "Italian"
    server_port: int = 8791
    instruct: str | None = None
    player_executable: str = "afplay"
    startup_timeout: float = 120.0
    _resolved_executable: str | None = field(default=None, init=False, repr=False)
    _resolved_player: str | None = field(default=None, init=False, repr=False)
    _server_process: subprocess.Popen[bytes] | None = field(default=None, init=False, repr=False)
    _server_log_handle: object | None = field(default=None, init=False, repr=False)
    _player_process: subprocess.Popen[bytes] | None = field(default=None, init=False, repr=False)
    _last_playback_started_at: float | None = field(default=None, init=False, repr=False)
    _response: HTTPResponse | None = field(default=None, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)
    _cancelled: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _owns_server: bool = field(default=False, init=False, repr=False)

    @property
    def server_log_path(self) -> Path:
        return Path.home() / ".local/share/argo/logs/qwen3-tts.log"

    def start(self) -> None:
        if self._resolved_executable is not None and self._resolved_player is not None:
            return

        executable = shutil.which(self.executable)
        if executable is None:
            raise VoiceDependencyError(
                "qwen_tts non trovato. Installa il backend Qwen3-TTS C e rendi "
                "l'eseguibile disponibile nel PATH."
            )
        player = shutil.which(self.player_executable)
        if player is None:
            raise VoiceDependencyError(
                "afplay non trovato. Il backend WAV Qwen3-TTS richiede macOS afplay."
            )
        if not self.model_path.exists() or not self.model_path.is_dir():
            raise VoiceDependencyError(f"Modello Qwen3-TTS non trovato: {self.model_path}")

        self._resolved_executable = executable
        self._resolved_player = player

        if self._server_http_available():
            return

        self.server_log_path.parent.mkdir(parents=True, exist_ok=True)
        log_handle = self.server_log_path.open("ab", buffering=0)
        self._server_log_handle = log_handle
        log_handle.write(b"\n--- ARGO Qwen3-TTS startup ---\n")

        self._server_process = subprocess.Popen(
            [
                executable,
                "-d",
                str(self.model_path),
                "--serve",
                str(self.server_port),
            ],
            stdin=subprocess.DEVNULL,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
        )
        self._owns_server = True

        try:
            self._wait_until_ready()
        except BaseException:
            self.close()
            raise

    def _wait_until_ready(self) -> None:
        deadline = time.monotonic() + self.startup_timeout
        while time.monotonic() < deadline:
            process = self._server_process
            if process is not None and process.poll() is not None:
                details = self._server_log_tail()
                raise VoiceError(
                    "Il server Qwen3-TTS si è arrestato durante l'avvio."
                    + (f" Log: {details}" if details else "")
                )
            if self._server_http_available():
                self._warmup_server(deadline)
                return
            time.sleep(0.1)

        details = self._server_log_tail()
        raise VoiceError(
            f"Timeout ({self.startup_timeout:.0f}s) durante l'avvio del server Qwen3-TTS."
            + (f" Log: {details}" if details else "")
        )

    def _server_http_available(self) -> bool:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.server_port}/v1/tts",
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=0.35):
                return True
        except urllib.error.HTTPError as error:
            return error.code in {400, 404, 405, 422}
        except (urllib.error.URLError, TimeoutError):
            return False

    def _warmup_server(self, deadline: float) -> None:
        remaining = max(1.0, deadline - time.monotonic())
        payload: dict[str, object] = {
            "text": "Ciao.",
            "speaker": self.speaker,
            "language": self.language,
        }
        if self.instruct:
            payload["instruct"] = self.instruct
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.server_port}/v1/tts",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=remaining) as response:
                response.read()
        except (urllib.error.URLError, TimeoutError) as error:
            details = self._server_log_tail()
            raise VoiceError(
                f"Qwen3-TTS ha aperto la porta ma non è diventato pronto: {error}."
                + (f" Log: {details}" if details else "")
            ) from error

    @staticmethod
    def _clean_text(text: str) -> str:
        cleaned = text.strip()
        cleaned = re.sub(
            r"^\s*(?:assistant|assistente)\s*(?::|\n)+\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"```(?:\w+)?\s*", "", cleaned)
        cleaned = cleaned.replace("```", "")
        cleaned = re.sub(r"(?m)^#{1,6}\s+", "", cleaned)
        cleaned = cleaned.replace("**", "").replace("__", "")
        return cleaned.strip()

    def speak(self, text: str) -> None:
        self.start()
        self._cancelled.clear()
        cleaned_text = self._clean_text(text)
        if not cleaned_text:
            return

        payload: dict[str, object] = {
            "text": cleaned_text,
            "speaker": self.speaker,
            "language": self.language,
        }
        if self.instruct:
            payload["instruct"] = self.instruct

        request = urllib.request.Request(
            f"http://127.0.0.1:{self.server_port}/v1/tts",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        response: HTTPResponse | None = None
        wav_path: Path | None = None
        try:
            response = urllib.request.urlopen(request, timeout=120)
            with self._lock:
                self._response = response
            wav_bytes = response.read()
            if self._cancelled.is_set():
                return
            if len(wav_bytes) < 44 or wav_bytes[:4] != b"RIFF":
                preview = wav_bytes[:500].decode("utf-8", errors="replace")
                raise VoiceError(
                    "Qwen3-TTS non ha restituito un file WAV valido."
                    + (f" Risposta: {preview}" if preview else "")
                )

            with tempfile.NamedTemporaryFile(
                prefix="argo-qwen-",
                suffix=".wav",
                delete=False,
            ) as wav_file:
                wav_file.write(wav_bytes)
                wav_path = Path(wav_file.name)

            assert self._resolved_player is not None
            player = subprocess.Popen(
                [self._resolved_player, str(wav_path)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            self._last_playback_started_at = time.perf_counter()
            with self._lock:
                self._player_process = player

            return_code = player.wait()
            if self._cancelled.is_set() and return_code in (-15, -9):
                return
            if return_code != 0:
                stderr = player.stderr
                detail = ""
                if stderr is not None:
                    detail = stderr.read().decode("utf-8", errors="replace").strip()
                suffix = f" Dettaglio afplay: {detail[-800:]}" if detail else ""
                raise VoiceError(
                    f"Riproduzione Qwen3-TTS non riuscita (afplay exit {return_code}).{suffix}"
                )
        except urllib.error.HTTPError as error:
            if not self._cancelled.is_set():
                body = error.read().decode("utf-8", errors="replace").strip()
                detail = f" — {body[:500]}" if body else ""
                raise VoiceError(f"Qwen3-TTS HTTP {error.code}: {error.reason}{detail}") from error
        except urllib.error.URLError as error:
            if not self._cancelled.is_set():
                raise VoiceError(f"Qwen3-TTS non raggiungibile: {error}") from error
        finally:
            if response is not None:
                response.close()
            with self._lock:
                self._response = None
                self._player_process = None
            if wav_path is not None:
                try:
                    wav_path.unlink()
                except OSError:
                    pass

    @property
    def last_playback_started_at(self) -> float | None:
        return self._last_playback_started_at

    def drain(self) -> None:
        """Playback is synchronous for the WAV backend, so there is nothing to drain."""

    def stop(self) -> None:
        self._cancelled.set()
        with self._lock:
            response = self._response
            player = self._player_process
        if response is not None:
            close = getattr(response, "close", None)
            if callable(close):
                close()
        if player is not None and player.poll() is None:
            player.terminate()
            try:
                player.wait(timeout=1)
            except subprocess.TimeoutExpired:
                player.kill()
                player.wait(timeout=1)

    def close(self) -> None:
        self.stop()
        process = self._server_process
        if self._owns_server and process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
        self._server_process = None
        self._owns_server = False
        log_handle = self._server_log_handle
        if log_handle is not None:
            close = getattr(log_handle, "close", None)
            if callable(close):
                close()
        self._server_log_handle = None
        self._resolved_executable = None
        self._resolved_player = None

    def _server_log_tail(self, max_bytes: int = 4000) -> str:
        try:
            data = self.server_log_path.read_bytes()
        except OSError:
            return ""
        return data[-max_bytes:].decode("utf-8", errors="replace").strip()


@dataclass(slots=True)
class FallbackSpeaker:
    """Use a neural speaker when available, otherwise keep macOS say operational."""

    primary: Speaker
    fallback: Speaker
    _active: Speaker | None = field(default=None, init=False, repr=False)

    @property
    def using_fallback(self) -> bool:
        return self._active is self.fallback

    @property
    def last_playback_started_at(self) -> float | None:
        if self._active is None:
            return None
        value = getattr(self._active, "last_playback_started_at", None)
        return value if isinstance(value, float) else None

    def start(self) -> None:
        if self._active is not None:
            return
        try:
            start = getattr(self.primary, "start", None)
            if callable(start):
                start()
            self._active = self.primary
        except (VoiceDependencyError, VoiceError):
            start = getattr(self.fallback, "start", None)
            if callable(start):
                start()
            self._active = self.fallback

    def speak(self, text: str) -> None:
        self.start()
        assert self._active is not None
        self._active.speak(text)

    def drain(self) -> None:
        if self._active is None:
            return
        drain = getattr(self._active, "drain", None)
        if callable(drain):
            drain()

    def stop(self) -> None:
        if self._active is None:
            return
        stop = getattr(self._active, "stop", None)
        if callable(stop):
            stop()

    def close(self) -> None:
        for backend in (self.primary, self.fallback):
            close = getattr(backend, "close", None)
            if callable(close):
                close()
        self._active = None
