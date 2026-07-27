from argo.memory.engine import MemoryEngine
from argo.memory.models import MemoryCategory


def test_extract_returns_expected_categories():
    engine = MemoryEngine()

    result = engine.extract(
        "Mi chiamo Marco. Produco musica hip hop. Uso Ableton Live 12. Vivo a Brescia."
    )

    categories = {memory.category for memory in result}

    assert MemoryCategory.IDENTITY in categories
    assert MemoryCategory.PROFESSION in categories
    assert MemoryCategory.SOFTWARE in categories
    assert MemoryCategory.LOCATION in categories


def test_extract_removes_duplicate_memories():
    engine = MemoryEngine()

    result = engine.extract("Uso Ableton Live 12. Uso ableton   live 12.")

    software = [memory for memory in result if memory.category == MemoryCategory.SOFTWARE]

    assert len(software) == 1


def test_extract_returns_empty_list_for_irrelevant_text():
    engine = MemoryEngine()

    result = engine.extract("Oggi il cielo è nuvoloso e ho mangiato una pizza.")

    assert result == []


def test_extract_returns_normalized_values():
    engine = MemoryEngine()

    result = engine.extract("Uso   Ableton    Live 12.")

    software = next(memory for memory in result if memory.category == MemoryCategory.SOFTWARE)

    assert software.value == "Ableton Live 12"
