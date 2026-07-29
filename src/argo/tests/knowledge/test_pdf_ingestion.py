from pathlib import Path
from typing import cast

import fitz  # type: ignore[import-untyped]

from argo.knowledge.chunker import TextChunker
from argo.knowledge.embedder import Embedder
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.service import KnowledgeService
from argo.memory.database import Database


class FakeEmbedder:
    def embed(self, text: str) -> list[float]:
        return [float(len(text)), 1.0]


def test_pdf_ingestion_persists_page_metadata(tmp_path: Path) -> None:
    pdf_path = tmp_path / "guide.pdf"
    pdf = fitz.open()
    first = pdf.new_page()
    first.insert_text((72, 72), "alpha beta gamma")
    second = pdf.new_page()
    second.insert_text((72, 72), "delta epsilon zeta")
    pdf.save(pdf_path)
    pdf.close()

    database = Database(tmp_path / "argo.db")
    database.initialize()
    repository = KnowledgeRepository(database)
    service = KnowledgeService(
        repository=repository,
        chunker=TextChunker(chunk_size=20, overlap=0),
        embedder=cast(Embedder, FakeEmbedder()),
    )

    result = service.import_file(pdf_path)
    chunks = repository.get_chunks(result.item_id)

    assert result.chunk_count == 2
    assert [chunk.page_number for chunk in chunks] == [1, 2]
    assert chunks[0].metadata["section_ordinal"] == 0
    assert chunks[1].metadata["section_ordinal"] == 1
