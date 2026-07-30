from __future__ import annotations

import hashlib
from pathlib import Path

from argo.knowledge.chunker import TextChunker
from argo.knowledge.documents import ParsedDocument
from argo.knowledge.embedder import Embedder, OllamaEmbedder
from argo.knowledge.ingestion import (
    IngestionTimer,
    KnowledgeBatchResult,
    KnowledgeChunkDraft,
    KnowledgeImportFailure,
    KnowledgeImportResult,
)
from argo.knowledge.models import KnowledgeChunk, KnowledgeItem, KnowledgeSourceType
from argo.knowledge.parsers.registry import DocumentParserRegistry
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.retriever import KnowledgeRetriever, RankedKnowledgeChunk


class KnowledgeService:
    """Coordinate document parsing, atomic ingestion and retrieval."""

    def __init__(
        self,
        repository: KnowledgeRepository,
        parser_registry: DocumentParserRegistry | None = None,
        chunker: TextChunker | None = None,
        embedder: Embedder | None = None,
        retriever: KnowledgeRetriever | None = None,
    ) -> None:
        self.repository = repository
        self.parser_registry = parser_registry or DocumentParserRegistry()
        self.chunker = chunker or TextChunker()
        self.embedder = embedder or OllamaEmbedder()
        self.retriever = retriever or KnowledgeRetriever()

    def import_file(self, path: Path) -> KnowledgeImportResult:
        timer = IngestionTimer()
        resolved_path = path.expanduser().resolve()
        document = self.parser_registry.parse(resolved_path)
        content_hash = self._hash_content(document.content)
        existing = self.repository.get_item_by_hash(content_hash)

        if existing is not None:
            if existing.id is None:
                raise RuntimeError("Persisted knowledge item has no id.")
            return self._result(
                document=document,
                item_id=existing.id,
                chunk_count=len(self.repository.get_chunks(existing.id)),
                content_hash=content_hash,
                duplicate=True,
                elapsed_seconds=timer.elapsed(),
            )

        drafts = self._build_chunk_drafts(document)
        if not drafts:
            raise ValueError("Document produced no knowledge chunks.")

        item_id = self.repository.create_item_with_chunks(
            self._knowledge_item(document, content_hash),
            drafts,
        )
        return self._result(
            document=document,
            item_id=item_id,
            chunk_count=len(drafts),
            content_hash=content_hash,
            duplicate=False,
            elapsed_seconds=timer.elapsed(),
        )

    def import_path(
        self,
        path: Path,
        *,
        recursive: bool = True,
    ) -> KnowledgeBatchResult:
        """Import one file or all supported files in a directory."""

        timer = IngestionTimer()
        resolved_path = path.expanduser().resolve()
        if not resolved_path.exists():
            raise FileNotFoundError(f"Path not found: {resolved_path}")

        if resolved_path.is_file():
            candidates = [resolved_path]
            skipped_files = 0
        elif resolved_path.is_dir():
            iterator = resolved_path.rglob("*") if recursive else resolved_path.glob("*")
            files = sorted(candidate for candidate in iterator if candidate.is_file())
            supported = self.supported_suffixes()
            candidates = [candidate for candidate in files if candidate.suffix.lower() in supported]
            skipped_files = len(files) - len(candidates)
        else:
            raise ValueError(f"Path is neither a file nor a directory: {resolved_path}")

        imported: list[KnowledgeImportResult] = []
        failures: list[KnowledgeImportFailure] = []
        for candidate in candidates:
            try:
                imported.append(self.import_file(candidate))
            except Exception as error:
                failures.append(KnowledgeImportFailure(path=candidate, error=str(error)))

        return KnowledgeBatchResult(
            imported=tuple(imported),
            failures=tuple(failures),
            skipped_files=skipped_files,
            elapsed_seconds=timer.elapsed(),
        )

    def parse_file(self, path: Path) -> ParsedDocument:
        """Parse a supported document without persisting it."""

        return self.parser_registry.parse(path.expanduser().resolve())

    def supported_suffixes(self) -> frozenset[str]:
        """Return every file suffix supported by the parser registry."""

        return frozenset(
            suffix
            for parser in self.parser_registry.parsers
            for suffix in parser.supported_suffixes
        )

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        minimum_score: float = 0.0,
    ) -> list[KnowledgeChunk]:
        return [
            result.chunk
            for result in self.search_ranked(
                query,
                limit=limit,
                minimum_score=minimum_score,
            )
        ]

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
            raise ValueError("limit must be greater than zero.")

        query_embedding = self.embedder.embed(normalized_query)
        return self.retriever.rank(
            query_embedding,
            self._all_chunks(),
            limit=limit,
            minimum_score=minimum_score,
        )

    def _build_chunk_drafts(
        self,
        document: ParsedDocument,
    ) -> list[KnowledgeChunkDraft]:
        drafts: list[KnowledgeChunkDraft] = []
        global_index = 0

        for section in document.sections:
            for text_chunk in self.chunker.split(section.text):
                drafts.append(
                    KnowledgeChunkDraft(
                        chunk_index=global_index,
                        content=text_chunk.content,
                        page_number=section.page_number,
                        token_count=text_chunk.token_count,
                        metadata={
                            "source_uri": str(document.source_path),
                            "section_ordinal": section.ordinal,
                            **section.metadata,
                        },
                        embedding=self.embedder.embed(text_chunk.content),
                    )
                )
                global_index += 1

        return drafts

    @staticmethod
    def _knowledge_item(document: ParsedDocument, content_hash: str) -> KnowledgeItem:
        return KnowledgeItem(
            title=document.title,
            source_type=KnowledgeSourceType.FILE,
            source_uri=str(document.source_path),
            file_type=document.file_type,
            content_hash=content_hash,
            metadata={
                **document.metadata,
                "section_count": len(document.sections),
                "character_count": len(document.content),
            },
        )

    @staticmethod
    def _result(
        *,
        document: ParsedDocument,
        item_id: int,
        chunk_count: int,
        content_hash: str,
        duplicate: bool,
        elapsed_seconds: float,
    ) -> KnowledgeImportResult:
        return KnowledgeImportResult(
            item_id=item_id,
            title=document.title,
            source_uri=str(document.source_path),
            file_type=document.file_type,
            section_count=len(document.sections),
            chunk_count=chunk_count,
            character_count=len(document.content),
            content_hash=content_hash,
            duplicate=duplicate,
            elapsed_seconds=elapsed_seconds,
        )

    def _all_chunks(self) -> list[KnowledgeChunk]:
        chunks: list[KnowledgeChunk] = []
        for item in self.repository.list_items():
            if item.id is not None:
                chunks.extend(self.repository.get_chunks(item.id))
        return chunks

    @staticmethod
    def _hash_content(content: str) -> str:
        normalized = " ".join(content.split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


__all__ = ["KnowledgeBatchResult", "KnowledgeImportResult", "KnowledgeService"]
