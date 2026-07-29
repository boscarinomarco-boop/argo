from argo.memory.models import Memory, MemoryCategory
from argo.memory.retrieval import MemoryRetriever


def test_retrieve_matches_memory_value() -> None:
    retriever = MemoryRetriever()

    memories = [
        Memory(
            category=MemoryCategory.LOCATION,
            value="Brescia",
        ),
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="Ableton Live 12",
        ),
    ]

    result = retriever.retrieve(
        query="Quale versione di Ableton uso?",
        memories=memories,
    )

    assert result == [memories[1]]


def test_retrieve_matches_category_hint() -> None:
    retriever = MemoryRetriever()

    memories = [
        Memory(
            category=MemoryCategory.LOCATION,
            value="Brescia",
        ),
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="Ableton Live 12",
        ),
    ]

    result = retriever.retrieve(
        query="Dove vivo?",
        memories=memories,
    )

    assert memories[0] in result
    assert memories[1] not in result


def test_retrieve_includes_identity_context() -> None:
    retriever = MemoryRetriever()

    identity = Memory(
        category=MemoryCategory.IDENTITY,
        value="Marco",
    )

    result = retriever.retrieve(
        query="Aiutami con questo problema",
        memories=[identity],
    )

    assert result == [identity]


def test_retrieve_excludes_irrelevant_memory() -> None:
    retriever = MemoryRetriever()

    memory = Memory(
        category=MemoryCategory.SOFTWARE,
        value="Ableton Live 12",
    )

    result = retriever.retrieve(
        query="Cosa posso cucinare stasera?",
        memories=[memory],
    )

    assert result == []


def test_retrieve_respects_limit() -> None:
    retriever = MemoryRetriever(
        limit=2,
        minimum_score=0,
    )

    memories = [
        Memory(
            category=MemoryCategory.GENERAL,
            value=f"Memoria {index}",
        )
        for index in range(5)
    ]

    result = retriever.retrieve(
        query="memoria",
        memories=memories,
    )

    assert len(result) == 2


def test_retrieve_prefers_higher_confidence() -> None:
    retriever = MemoryRetriever()

    lower_confidence = Memory(
        category=MemoryCategory.SOFTWARE,
        value="Ableton",
        confidence=0.4,
    )

    higher_confidence = Memory(
        category=MemoryCategory.SOFTWARE,
        value="Ableton Live 12",
        confidence=1.0,
    )

    result = retriever.retrieve(
        query="Quale Ableton uso?",
        memories=[
            lower_confidence,
            higher_confidence,
        ],
    )

    assert result[0] == higher_confidence
