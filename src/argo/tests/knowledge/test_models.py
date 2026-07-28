import pytest

from argo.knowledge.models import KnowledgeChunk, KnowledgeItem, KnowledgeSourceType


def test_knowledge_item_requires_title() -> None:
    with pytest.raises(ValueError, match="title"):
        KnowledgeItem(title=" ", source_type=KnowledgeSourceType.FILE, content_hash="abc")


def test_knowledge_item_requires_hash() -> None:
    with pytest.raises(ValueError, match="hash"):
        KnowledgeItem(title="Manual", source_type=KnowledgeSourceType.FILE, content_hash=" ")


def test_knowledge_chunk_validates_values() -> None:
    with pytest.raises(ValueError, match="knowledge_item_id"):
        KnowledgeChunk(knowledge_item_id=0, chunk_index=0, content="Text")
    with pytest.raises(ValueError, match="chunk_index"):
        KnowledgeChunk(knowledge_item_id=1, chunk_index=-1, content="Text")
    with pytest.raises(ValueError, match="content"):
        KnowledgeChunk(knowledge_item_id=1, chunk_index=0, content=" ")
