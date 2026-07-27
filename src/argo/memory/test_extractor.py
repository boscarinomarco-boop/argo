from argo.memory.extractor import MemoryExtractor
from argo.memory.models import MemoryCategory


def test_extract_identity():
    memories = MemoryExtractor().extract(
        "Mi chiamo Marco."
    )

    assert memories[0].category == MemoryCategory.IDENTITY
    assert memories[0].value == "Marco"


def test_extract_profession():
    memories = MemoryExtractor().extract(
        "Sono un produttore musicale."
    )

    assert memories[0].category == MemoryCategory.PROFESSION


def test_extract_location():
    memories = MemoryExtractor().extract(
        "Vivo a Brescia."
    )

    assert memories[0].category == MemoryCategory.LOCATION


def test_extract_software():
    memories = MemoryExtractor().extract(
        "Uso Ableton Live."
    )

    assert memories[0].category == MemoryCategory.SOFTWARE