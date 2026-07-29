import pytest

from argo.knowledge.models import KnowledgeChunk
from argo.knowledge.retriever import KnowledgeRetriever


def _chunk(
    *,
    chunk_id: int,
    chunk_index: int,
    content: str,
    embedding: list[float] | None,
) -> KnowledgeChunk:
    return KnowledgeChunk(
        id=chunk_id,
        knowledge_item_id=1,
        chunk_index=chunk_index,
        content=content,
        token_count=1,
        embedding=embedding,
    )


def test_cosine_similarity_returns_one_for_identical_vectors() -> None:
    similarity = KnowledgeRetriever.cosine_similarity(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 3.0],
    )

    assert similarity == pytest.approx(1.0)


def test_cosine_similarity_returns_zero_for_orthogonal_vectors() -> None:
    similarity = KnowledgeRetriever.cosine_similarity(
        [1.0, 0.0],
        [0.0, 1.0],
    )

    assert similarity == pytest.approx(0.0)


def test_cosine_similarity_returns_zero_for_zero_vector() -> None:
    similarity = KnowledgeRetriever.cosine_similarity(
        [0.0, 0.0],
        [1.0, 1.0],
    )

    assert similarity == pytest.approx(0.0)


def test_cosine_similarity_rejects_empty_vectors() -> None:
    with pytest.raises(
        ValueError,
        match="Embedding vectors cannot be empty",
    ):
        KnowledgeRetriever.cosine_similarity([], [1.0])


def test_cosine_similarity_rejects_different_dimensions() -> None:
    with pytest.raises(
        ValueError,
        match="must have the same dimensions",
    ):
        KnowledgeRetriever.cosine_similarity(
            [1.0, 2.0],
            [1.0],
        )


def test_rank_orders_chunks_by_similarity() -> None:
    retriever = KnowledgeRetriever()

    chunks = [
        _chunk(
            chunk_id=1,
            chunk_index=0,
            content="least relevant",
            embedding=[0.0, 1.0],
        ),
        _chunk(
            chunk_id=2,
            chunk_index=1,
            content="most relevant",
            embedding=[1.0, 0.0],
        ),
        _chunk(
            chunk_id=3,
            chunk_index=2,
            content="partially relevant",
            embedding=[0.8, 0.2],
        ),
    ]

    results = retriever.rank(
        [1.0, 0.0],
        chunks,
        limit=3,
    )

    assert [
        result.chunk.content
        for result in results
    ] == [
        "most relevant",
        "partially relevant",
        "least relevant",
    ]

    assert results[0].score == pytest.approx(1.0)
    assert results[1].score > results[2].score


def test_rank_applies_limit() -> None:
    retriever = KnowledgeRetriever()

    chunks = [
        _chunk(
            chunk_id=1,
            chunk_index=0,
            content="first",
            embedding=[1.0, 0.0],
        ),
        _chunk(
            chunk_id=2,
            chunk_index=1,
            content="second",
            embedding=[0.9, 0.1],
        ),
    ]

    results = retriever.rank(
        [1.0, 0.0],
        chunks,
        limit=1,
    )

    assert len(results) == 1
    assert results[0].chunk.content == "first"


def test_rank_applies_minimum_score() -> None:
    retriever = KnowledgeRetriever()

    chunks = [
        _chunk(
            chunk_id=1,
            chunk_index=0,
            content="accepted",
            embedding=[1.0, 0.0],
        ),
        _chunk(
            chunk_id=2,
            chunk_index=1,
            content="rejected",
            embedding=[0.0, 1.0],
        ),
    ]

    results = retriever.rank(
        [1.0, 0.0],
        chunks,
        limit=10,
        minimum_score=0.5,
    )

    assert len(results) == 1
    assert results[0].chunk.content == "accepted"


def test_rank_skips_chunks_without_embedding() -> None:
    retriever = KnowledgeRetriever()

    chunks = [
        _chunk(
            chunk_id=1,
            chunk_index=0,
            content="without embedding",
            embedding=None,
        ),
        _chunk(
            chunk_id=2,
            chunk_index=1,
            content="with embedding",
            embedding=[1.0, 0.0],
        ),
    ]

    results = retriever.rank(
        [1.0, 0.0],
        chunks,
        limit=10,
    )

    assert len(results) == 1
    assert results[0].chunk.content == "with embedding"


def test_rank_rejects_empty_query_embedding() -> None:
    retriever = KnowledgeRetriever()

    with pytest.raises(
        ValueError,
        match="Query embedding cannot be empty",
    ):
        retriever.rank(
            [],
            [],
        )


def test_rank_rejects_invalid_limit() -> None:
    retriever = KnowledgeRetriever()

    with pytest.raises(
        ValueError,
        match="limit must be greater than zero",
    ):
        retriever.rank(
            [1.0],
            [],
            limit=0,
        )


@pytest.mark.parametrize(
    "minimum_score",
    [-1.1, 1.1],
)
def test_rank_rejects_invalid_minimum_score(
    minimum_score: float,
) -> None:
    retriever = KnowledgeRetriever()

    with pytest.raises(
        ValueError,
        match="minimum_score must be between",
    ):
        retriever.rank(
            [1.0],
            [],
            minimum_score=minimum_score,
        )
