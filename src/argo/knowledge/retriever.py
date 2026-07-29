from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Iterable

from argo.knowledge.models import KnowledgeChunk


@dataclass(slots=True, frozen=True)
class RankedKnowledgeChunk:
    """Knowledge chunk paired with its semantic similarity score."""

    chunk: KnowledgeChunk
    score: float


class KnowledgeRetriever:
    """Rank persisted knowledge chunks using cosine similarity."""

    def rank(
        self,
        query_embedding: list[float],
        chunks: Iterable[KnowledgeChunk],
        *,
        limit: int = 5,
        minimum_score: float = 0.0,
    ) -> list[RankedKnowledgeChunk]:
        if not query_embedding:
            raise ValueError("Query embedding cannot be empty.")

        if limit < 1:
            raise ValueError("limit must be greater than zero.")

        if not -1.0 <= minimum_score <= 1.0:
            raise ValueError("minimum_score must be between -1.0 and 1.0.")

        ranked: list[RankedKnowledgeChunk] = []

        for chunk in chunks:
            if not chunk.embedding:
                continue

            score = self.cosine_similarity(
                query_embedding,
                chunk.embedding,
            )

            if score < minimum_score:
                continue

            ranked.append(
                RankedKnowledgeChunk(
                    chunk=chunk,
                    score=score,
                )
            )

        ranked.sort(
            key=lambda result: (
                result.score,
                -(result.chunk.id or 0),
            ),
            reverse=True,
        )

        return ranked[:limit]

    @staticmethod
    def cosine_similarity(
        left: list[float],
        right: list[float],
    ) -> float:
        if not left or not right:
            raise ValueError("Embedding vectors cannot be empty.")

        if len(left) != len(right):
            raise ValueError(
                "Embedding vectors must have the same dimensions."
            )

        dot_product = sum(
            left_value * right_value
            for left_value, right_value in zip(
                left,
                right,
                strict=True,
            )
        )
        left_norm = sqrt(
            sum(value * value for value in left)
        )
        right_norm = sqrt(
            sum(value * value for value in right)
        )

        if left_norm == 0.0 or right_norm == 0.0:
            return 0.0

        similarity = dot_product / (left_norm * right_norm)

        return max(-1.0, min(1.0, similarity))


__all__ = [
    "KnowledgeRetriever",
    "RankedKnowledgeChunk",
]
