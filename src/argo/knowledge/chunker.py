from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TextChunk:
    index: int
    content: str
    token_count: int


class TextChunker:
    """Split text into deterministic, overlapping word chunks."""

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        if chunk_size < 1:
            raise ValueError("chunk_size must be greater than zero.")
        if overlap < 0:
            raise ValueError("overlap cannot be negative.")
        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size.")

        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str) -> list[TextChunk]:
        words = text.split()
        if not words:
            return []

        chunks: list[TextChunk] = []
        step = self.chunk_size - self.overlap

        for index, start in enumerate(range(0, len(words), step)):
            chunk_words = words[start : start + self.chunk_size]
            if not chunk_words:
                break

            chunks.append(
                TextChunk(
                    index=index,
                    content=" ".join(chunk_words),
                    token_count=len(chunk_words),
                )
            )

            if start + self.chunk_size >= len(words):
                break

        return chunks
