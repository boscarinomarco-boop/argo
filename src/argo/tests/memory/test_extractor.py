from argo.memory.extractor import MemoryExtractor
from argo.memory.models import MemoryCategory


def test_extract_identity() -> None:
    memories = MemoryExtractor().extract("Mi chiamo Marco.")

    assert len(memories) == 1
    assert memories[0].category == MemoryCategory.IDENTITY
    assert memories[0].value == "Marco"


def test_extract_profession() -> None:
    memories = MemoryExtractor().extract(
        "Sono un produttore musicale."
    )

    assert any(
        memory.category == MemoryCategory.PROFESSION
        for memory in memories
    )


def test_extract_location() -> None:
    memories = MemoryExtractor().extract("Vivo a Brescia.")

    assert len(memories) == 1
    assert memories[0].category == MemoryCategory.LOCATION
    assert memories[0].value == "Brescia"


def test_extract_software() -> None:
    memories = MemoryExtractor().extract("Uso Ableton Live.")

    assert len(memories) == 1
    assert memories[0].category == MemoryCategory.SOFTWARE
    assert memories[0].value == "Ableton Live"