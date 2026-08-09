from __future__ import annotations

from argo.voice.text import AssistantPrefixFilter


def test_strips_assistant_prefix_in_one_chunk() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("assistant\n\nCiao Marco.") == "Ciao Marco."


def test_strips_assistant_prefix_split_across_chunks() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("assi") == ""
    assert cleaner.feed("stant") == ""
    assert cleaner.feed("\n\nCiao") == "Ciao"


def test_strips_assistant_colon_prefix() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("Assistant: Ciao Marco.") == "Ciao Marco."


def test_strips_token_style_prefix() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("<|assistant|>\nCiao.") == "Ciao."


def test_preserves_normal_response() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("Ciao Marco.") == "Ciao Marco."


def test_preserves_word_starting_with_assistant() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("Assistantship is a word.") == "Assistantship is a word."


def test_releases_following_chunks_unchanged() -> None:
    cleaner = AssistantPrefixFilter()

    assert cleaner.feed("assistant\n") == ""
    assert cleaner.feed("Ciao ") == "Ciao "
    assert cleaner.feed("Marco.") == "Marco."
