from pathlib import Path

from argo.cognition.models import CognitiveRequest, IntentKind, UserIntent
from argo.memory.database import Database
from argo.memory_engine import (
    CognitiveMemoryRepository,
    CognitiveMemoryService,
    ConversationTurn,
    MemoryContextProvider,
    MemoryKind,
    MemoryQuery,
    MemoryRecord,
    RuleBasedMemoryConsolidator,
)


def build_service(tmp_path: Path) -> CognitiveMemoryService:
    database = Database(tmp_path / "argo.db")
    database.initialize()
    return CognitiveMemoryService(CognitiveMemoryRepository(database))


def test_persists_and_deduplicates_memory(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    first = service.remember(MemoryRecord(MemoryKind.PROFILE, "Preferisco risposte dirette"))
    second = service.remember(MemoryRecord(MemoryKind.PROFILE, "  preferisco risposte dirette "))
    assert first.id == second.id
    assert len(service.repository.list()) == 1


def test_recall_ranks_relevant_memory(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    service.remember(MemoryRecord(MemoryKind.PROFILE, "Marco lavora nella produzione musicale"))
    service.remember(MemoryRecord(MemoryKind.PROFILE, "Marco preferisce vacanze nella natura"))
    results = service.recall(MemoryQuery(text="produzione musicale", limit=1))
    assert results[0].memory.content.endswith("produzione musicale")


def test_consolidator_creates_typed_memories(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    report = RuleBasedMemoryConsolidator(service).consolidate(
        [
            ConversationTurn("user", "Preferisco lavorare con milestone verificabili."),
            ConversationTurn("assistant", "Va bene."),
        ],
        conversation_id="42",
    )
    memories = service.repository.list()
    assert report.created == 1
    assert memories[0].kind is MemoryKind.PROFILE
    assert memories[0].conversation_id == "42"


def test_context_provider_adapts_memory_to_cognitive_runtime(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    service.remember(MemoryRecord(MemoryKind.PROCEDURAL, "Il workflow usa pytest mypy e ruff"))
    provider = MemoryContextProvider(service)
    context = provider.retrieve(
        CognitiveRequest("Qual è il workflow di verifica?"),
        UserIntent(IntentKind.ANSWER, "recall workflow"),
    )
    assert context
    assert context[0].source.startswith("memory:procedural:")
