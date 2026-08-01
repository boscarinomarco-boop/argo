from __future__ import annotations

import threading
import time

from argo.voice.streaming import SentenceSegmenter, SpeechQueue


def test_sentence_segmenter_emits_complete_sentences() -> None:
    segmenter = SentenceSegmenter()

    assert segmenter.feed("Ciao Marco. Come") == ["Ciao Marco."]
    assert segmenter.feed(" stai?") == ["Come stai?"]
    assert segmenter.flush() is None


def test_sentence_segmenter_flushes_final_fragment() -> None:
    segmenter = SentenceSegmenter()

    assert segmenter.feed("Risposta senza punto") == []
    assert segmenter.flush() == "Risposta senza punto"


def test_speech_queue_keeps_producer_non_blocking() -> None:
    spoken: list[str] = []

    def slow_speak(text: str) -> None:
        time.sleep(0.02)
        spoken.append(text)

    speech = SpeechQueue(slow_speak)
    started = time.perf_counter()
    speech.enqueue("prima")
    speech.enqueue("seconda")
    enqueue_elapsed = time.perf_counter() - started
    speech.wait()
    speech.close()

    assert enqueue_elapsed < 0.02
    assert spoken == ["prima", "seconda"]
    assert speech.first_started_at is not None


def test_speech_queue_cancel_stops_current_and_discards_pending() -> None:
    started = threading.Event()
    released = threading.Event()
    spoken: list[str] = []
    stop_calls: list[bool] = []

    def blocking_speak(text: str) -> None:
        spoken.append(text)
        started.set()
        released.wait(timeout=1)

    def stop_speaking() -> None:
        stop_calls.append(True)
        released.set()

    speech = SpeechQueue(blocking_speak, stop_speaking=stop_speaking)
    speech.enqueue("prima")
    speech.enqueue("seconda")
    assert started.wait(timeout=1)
    speech.cancel()
    speech.wait()
    speech.close()

    assert speech.cancelled is True
    assert stop_calls == [True]
    assert spoken == ["prima"]


def test_speech_queue_calls_on_first_start_once() -> None:
    spoken: list[str] = []
    starts: list[bool] = []

    speech = SpeechQueue(
        spoken.append,
        on_first_start=lambda: starts.append(True),
    )
    speech.enqueue("prima")
    speech.enqueue("seconda")
    speech.wait()
    speech.close()

    assert spoken == ["prima", "seconda"]
    assert starts == [True]
