from argo.memory.models import Memory, MemoryCategory
from argo.memory.normalizer import MemoryNormalizer


def test_normalize_cleans_display_value() -> None:
    normalizer = MemoryNormalizer()

    memory = Memory(
        category=MemoryCategory.SOFTWARE,
        value="  Ableton   Live 12  ",
    )

    result = normalizer.normalize(memory)

    assert result.category == MemoryCategory.SOFTWARE
    assert result.value == "Ableton Live 12"
    assert result.source == "rule"
    assert result.confidence == 1.0


def test_normalize_removes_spaces_before_punctuation() -> None:
    normalizer = MemoryNormalizer()

    memory = Memory(
        category=MemoryCategory.PROJECT,
        value="ARGO , assistente personale !",
    )

    result = normalizer.normalize(memory)

    assert result.value == "ARGO, assistente personale!"


def test_normalize_uses_default_source_when_empty() -> None:
    normalizer = MemoryNormalizer()

    memory = Memory(
        category=MemoryCategory.IDENTITY,
        value="Marco",
        source="   ",
    )

    result = normalizer.normalize(memory)

    assert result.source == "rule"


def test_normalize_clamps_confidence_above_one() -> None:
    normalizer = MemoryNormalizer()

    memory = Memory(
        category=MemoryCategory.LOCATION,
        value="Brescia",
        confidence=1.5,
    )

    result = normalizer.normalize(memory)

    assert result.confidence == 1.0


def test_normalize_clamps_confidence_below_zero() -> None:
    normalizer = MemoryNormalizer()

    memory = Memory(
        category=MemoryCategory.LOCATION,
        value="Brescia",
        confidence=-0.5,
    )

    result = normalizer.normalize(memory)

    assert result.confidence == 0.0


def test_normalize_for_comparison_is_case_insensitive() -> None:
    normalizer = MemoryNormalizer()

    first = normalizer.normalize_for_comparison("Ableton Live 12")
    second = normalizer.normalize_for_comparison("  ableton   LIVE 12  ")

    assert first == "ableton live 12"
    assert second == "ableton live 12"


def test_build_key_contains_category_and_normalized_value() -> None:
    normalizer = MemoryNormalizer()

    memory = Memory(
        category=MemoryCategory.SOFTWARE,
        value="  Ableton   LIVE 12 ",
    )

    key = normalizer.build_key(memory)

    assert key == "software:ableton live 12"


def test_normalize_many_removes_duplicate_memories() -> None:
    normalizer = MemoryNormalizer()

    memories = [
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="Ableton Live 12",
        ),
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="  ableton   live 12 ",
        ),
        Memory(
            category=MemoryCategory.LOCATION,
            value="Brescia",
        ),
    ]

    result = normalizer.normalize_many(memories)

    assert len(result) == 2

    assert result[0].category == MemoryCategory.SOFTWARE
    assert result[0].value == "Ableton Live 12"

    assert result[1].category == MemoryCategory.LOCATION
    assert result[1].value == "Brescia"


def test_normalize_many_does_not_merge_different_categories() -> None:
    normalizer = MemoryNormalizer()

    memories = [
        Memory(
            category=MemoryCategory.SOFTWARE,
            value="ARGO",
        ),
        Memory(
            category=MemoryCategory.PROJECT,
            value="ARGO",
        ),
    ]

    result = normalizer.normalize_many(memories)

    assert len(result) == 2
    assert result[0].category == MemoryCategory.SOFTWARE
    assert result[1].category == MemoryCategory.PROJECT


def test_normalize_many_discards_empty_values() -> None:
    normalizer = MemoryNormalizer()

    memories = [
        Memory(
            category=MemoryCategory.GENERAL,
            value="   ",
        ),
        Memory(
            category=MemoryCategory.IDENTITY,
            value="Marco",
        ),
    ]

    result = normalizer.normalize_many(memories)

    assert len(result) == 1
    assert result[0].value == "Marco"
