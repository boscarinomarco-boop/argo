import hashlib
from dataclasses import dataclass
from pathlib import Path

from argo.knowledge.chunker import TextChunker
from argo.knowledge.importer import TextFileImporter
from argo.knowledge.models import KnowledgeChunk, KnowledgeItem, KnowledgeSourceType
from argo.knowledge.repository import KnowledgeRepository


@dataclass(slots=True, frozen=True)
class KnowledgeImportResult:
    item_id: int
    chunk_count: int
    content_hash: str
    duplicate: bool


class KnowledgeService:
    """Coordinate document loading, chunking and knowledge persistence."""

    def __init__(
        self,
        repository: KnowledgeRepository,
        importer: TextFileImporter | None = None,
        chunker: TextChunker | None = None,
    ) -> None:
        self.repository = repository
        self.importer = importer or TextFileImporter()
        self.chunker = chunker or TextChunker()

    def import_file(self, path: Path) -> KnowledgeImportResult:
        document = self.importer.load(path)
        content_hash = self._hash_content(document.content)
        existing = self.repository.get_item_by_hash(content_hash)

        if existing is not None:
            if existing.id is None:
                raise RuntimeError("Persisted knowledge item has no id.")
            return KnowledgeImportResult(
                item_id=existing.id,
                chunk_count=len(self.repository.get_chunks(existing.id)),
                content_hash=content_hash,
                duplicate=True,
            )

        text_chunks = self.chunker.split(document.content)
        if not text_chunks:
            raise ValueError("Document produced no knowledge chunks.")

        item = KnowledgeItem(
            title=document.title,
            source_type=KnowledgeSourceType.FILE,
            source_uri=document.source_uri,
            file_type=document.file_type,
            content_hash=content_hash,
            metadata=document.metadata,
        )
        item_id = self.repository.create_item(item)

        chunks = [
            KnowledgeChunk(
                knowledge_item_id=item_id,
                chunk_index=chunk.index,
                content=chunk.content,
                token_count=chunk.token_count,
                metadata={"source_uri": document.source_uri},
            )
            for chunk in text_chunks
        ]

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

    @staticmethod
    def _hash_content(content: str) -> str:
        normalized = " ".join(content.split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
