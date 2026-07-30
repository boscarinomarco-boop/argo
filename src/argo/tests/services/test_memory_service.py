from argo.memory.models import Memory, MemoryCategory
from argo.services.memory_service import MemoryService


class FakeMemoryEngine:
    """Controllable memory extractor used by service tests."""

    def __init__(self, memories: list[Memory] | None = None) -> None:
        self.memories = memories or []
        self.received_texts: list[str] = []

    def extract(self, text: str) -> list[Memory]:
        self.received_texts.append(text)

        return list(self.memories)


class FakeMemoryRepository:
    """In-memory repository used by service tests."""

    def __init__(self) -> None:
        self.memories: list[Memory] = []
        self.records_data: list[dict[str, object]] = []
        self.deleted_ids: list[int] = []
        self.received_conversation_ids: list[int | None] = []

    def upsert_many(
        self,
        memories: list[Memory],
        source_conversation_id: int | None = None,
    ) -> list[int]:
        self.memories.extend(memories)
        self.received_conversation_ids.append(source_conversation_id)

        return list(
            range(
                1,
                len(memories) + 1,
            )
        )

    def get_memories(self) -> list[Memory]:
        return list(self.memories)

    def list_memories(self) -> list[dict[str, object]]:
        return list(self.records_data)

    def delete_memory(self, memory_id: int) -> None:
        self.deleted_ids.append(memory_id)


def test_learn_extracts_and_persists_memories() -> None:
    extracted_memories = [
        Memory(
            category=MemoryCategory.IDENTITY,
            value="Marco",
        ),
        Memory(
            category=MemoryCategory.LOCATION,
            value="Brescia",
        ),
    ]

    engine = FakeMemoryEngine(extracted_memories)
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    result = service.learn("Mi chiamo Marco e vivo a Brescia.")

    assert result == extracted_memories
    assert engine.received_texts == ["Mi chiamo Marco e vivo a Brescia."]
    assert repository.memories == extracted_memories
    assert repository.received_conversation_ids == [None]


def test_learn_passes_source_conversation_id() -> None:
    memory = Memory(
        category=MemoryCategory.SOFTWARE,
        value="Ableton Live 12",
    )

    engine = FakeMemoryEngine([memory])
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    service.learn(
        text="Uso Ableton Live 12.",
        source_conversation_id=42,
    )

    assert repository.received_conversation_ids == [42]


def test_learn_returns_empty_list_for_empty_text() -> None:
    engine = FakeMemoryEngine(
        [
            Memory(
                category=MemoryCategory.IDENTITY,
                value="Marco",
            )
        ]
    )
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    result = service.learn("   ")

    assert result == []
    assert engine.received_texts == []
    assert repository.memories == []


def test_learn_does_not_call_repository_when_nothing_is_extracted() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    result = service.learn("Oggi il cielo è nuvoloso.")

    assert result == []
    assert engine.received_texts == ["Oggi il cielo è nuvoloso."]
    assert repository.received_conversation_ids == []


def test_store_persists_supplied_memories() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    memories = [
        Memory(
            category=MemoryCategory.PROJECT,
            value="ARGO",
        ),
        Memory(
            category=MemoryCategory.GOAL,
            value="Creare un assistente personale",
        ),
    ]

    result = service.store(
        memories=memories,
        source_conversation_id=7,
    )

    assert result == [1, 2]
    assert repository.memories == memories
    assert repository.received_conversation_ids == [7]


def test_store_returns_empty_list_for_empty_collection() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    result = service.store([])

    assert result == []
    assert repository.memories == []
    assert repository.received_conversation_ids == []


def test_all_returns_domain_memories() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()

    repository.memories = [
        Memory(
            category=MemoryCategory.PREFERENCE,
            value="Istruzioni precise",
        )
    ]

    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    result = service.all()

    assert result == [
        Memory(
            category=MemoryCategory.PREFERENCE,
            value="Istruzioni precise",
        )
    ]


def test_records_returns_persistence_metadata() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()

    repository.records_data = [
        {
            "id": 1,
            "category": "software",
            "value": "Ableton Live 12",
            "normalized_value": "ableton live 12",
        }
    ]

    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    result = service.records()

    assert result == repository.records_data


def test_forget_deletes_memory() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()
    service = MemoryService(
        engine=engine,
        repository=repository,
    )

    service.forget(12)

    assert repository.deleted_ids == [12]


def test_extract_returns_candidates_without_persisting() -> None:
    candidate = Memory(
        category=MemoryCategory.PREFERENCE,
        value="Risposte precise",
    )
    engine = FakeMemoryEngine([candidate])
    repository = FakeMemoryRepository()
    service = MemoryService(engine=engine, repository=repository)

    result = service.extract("Preferisco risposte precise.")

    assert result == [candidate]
    assert engine.received_texts == ["Preferisco risposte precise."]
    assert repository.memories == []


def test_extract_ignores_empty_text() -> None:
    engine = FakeMemoryEngine()
    repository = FakeMemoryRepository()
    service = MemoryService(engine=engine, repository=repository)

    assert service.extract("   ") == []
    assert engine.received_texts == []
