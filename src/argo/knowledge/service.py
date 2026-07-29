from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from argo.knowledge.chunker import TextChunker
from argo.knowledge.embedder import Embedder, OllamaEmbedder
from argo.knowledge.importer import TextFileImporter
from argo.knowledge.models import (
    KnowledgeChunk,
    KnowledgeItem,
    KnowledgeSourceType,
)
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.retriever import (
    KnowledgeRetriever,
    RankedKnowledgeChunk,
)


@dataclass(slots=True, frozen=True)
class KnowledgeImportResult:
    item_id: int
    chunk_count: int
    content_hash: str
    duplicate: bool


class KnowledgeService:
    """Coordinate knowledge import, embedding and semantic retrieval."""

    def __init__(
        self,
        repository: KnowledgeRepository,
        importer: TextFileImporter | None = None,
        chunker: TextChunker | None = None,
        embedder: Embedder | None = None,
        retriever: KnowledgeRetriever | None = None,
    ) -> None:
        self.repository = repository
        self.importer = importer or TextFileImporter()
        self.chunker = chunker or TextChunker()
        self.embedder = embedder or OllamaEmbedder()
        self.retriever = retriever or KnowledgeRetriever()

    def import_file(self, path: Path) -> KnowledgeImportResult:
        document = self.importer.load(path)
        content_hash = self._hash_content(document.content)
        existing = self.repository.get_item_by_hash(content_hash)

        if existing is not None:
            if existing.id is None:
                raise RuntimeError(
                    "Persisted knowledge item has no id."
                )

            return KnowledgeImportResult(
                item_id=existing.id,
                chunk_count=len(
                    self.repository.get_chunks(existing.id)
                ),
                content_hash=content_hash,
                duplicate=True,
            )

        text_chunks = self.chunker.split(document.content)

        if not text_chunks:
            raise ValueError(
                "Document produced no knowledge chunks."
            )

        item = KnowledgeItem(
            title=document.title,
            source_type=KnowledgeSourceType.FILE,
            source_uri=document.source_uri,
            file_type=document.file_type,
            content_hash=content_hash,
            metadata=document.metadata,
        )
        item_id = self.repository.create_item(item)

        chunks: list[KnowledgeChunk] = []

        for chunk in text_chunks:
            embedding = self.embedder.embed(chunk.content)

            chunks.append(
                KnowledgeChunk(
                    knowledge_item_id=item_id,
                    chunk_index=chunk.index,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    metadata={
                        "source_uri": document.source_uri,
                    },
                    embedding=embedding,
                )
            )

        try:
            self.repository.replace_chunks(item_id, chunks)
        except Exception:
            self.repository.delete_item(item_id)
            raise

        return KnowledgeImportResult(
            item_id=item_id,
            chunk_count=len(chunks),
            content_hash=content_hash,
            duplicate=False,
        )

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        minimum_score: float = 0.0,
    ) -> list[KnowledgeChunk]:
        ranked = self.search_ranked(
            query,
            limit=limit,
            minimum_score=minimum_score,
        )

        return [result.chunk for result in ranked]

    def search_ranked(
        self,
        query: str,
        *,
        limit: int = 10,
        minimum_score: float = 0.0,
    ) -> list[RankedKnowledgeChunk]:
        normalized_query = query.strip()

        if not normalized_query:
            raise ValueError("Search query cannot be empty.")

        if limit < 1:
            raise ValueError(
                "limit must be greater than zero."
            )

        query_embedding = self.embedder.embed(
            normalized_query
        )
        chunks = self._all_chunks()

        return self.retriever.rank(
            query_embedding,
            chunks,
            limit=limit,
            minimum_score=minimum_score,
        )

    def _all_chunks(self) -> list[KnowledgeChunk]:
        chunks: list[KnowledgeChunk] = []

        for item in self.repository.list_items():
            if item.id is None:
                continue

            chunks.extend(
                self.repository.get_chunks(item.id)
            )

        return chunks

    @staticmethod
    def _hash_content(content: str) -> str:
        normalized = " ".join(content.split())

        return hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()


__all__ = [
    "KnowledgeImportResult",
    "KnowledgeService",
]
