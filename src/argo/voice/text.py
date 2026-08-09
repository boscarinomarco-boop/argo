from __future__ import annotations


class AssistantPrefixFilter:
    """Remove accidental assistant-role labels from the start of a streamed reply."""

    _MARKERS = (
        "assistant:",
        "assistant",
        "<|assistant|>",
    )

    def __init__(self) -> None:
        self._buffer = ""
        self._decided = False

    def feed(self, chunk: str) -> str:
        """Return safe response text while buffering only a possible role prefix."""

        if self._decided:
            return chunk

        self._buffer += chunk
        candidate = self._buffer.lstrip()

        if not candidate:
            return ""

        folded = candidate.casefold()

        if any(marker.startswith(folded) for marker in self._MARKERS):
            return ""

        for marker in self._MARKERS:
            if not folded.startswith(marker):
                continue

            remainder = candidate[len(marker) :]

            if marker == "assistant" and remainder:
                first = remainder[0]
                if first.isalnum() or first == "_":
                    return self._release_buffer()

            self._decided = True
            self._buffer = ""
            return remainder.lstrip(" \t\r\n:")

        return self._release_buffer()

    def flush(self) -> str:
        """Release any buffered text when the stream ends."""

        if self._decided or not self._buffer:
            return ""

        candidate = self._buffer.lstrip()
        folded = candidate.casefold()

        if folded in self._MARKERS:
            self._buffer = ""
            self._decided = True
            return ""

        return self._release_buffer()

    def _release_buffer(self) -> str:
        result = self._buffer
        self._buffer = ""
        self._decided = True
        return result
