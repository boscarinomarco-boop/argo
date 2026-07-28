import pytest

from argo.knowledge.chunker import TextChunker


def test_split_empty_text() -> None:
    assert TextChunker().split("   ") == []


def test_split_text_with_overlap() -> None:
    chunks = TextChunker(chunk_size=4, overlap=1).split("one two three four five six seven")
    assert [chunk.content for chunk in chunks] == [
        "one two three four",
        "four five six seven",
    ]
    assert [chunk.token_count for chunk in chunks] == [4, 4]


def test_invalid_configuration() -> None:
    with pytest.raises(ValueError):
        TextChunker(chunk_size=0)
    with pytest.raises(ValueError):
        TextChunker(chunk_size=10, overlap=10)
