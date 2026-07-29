from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from argo.config import Settings
from argo.knowledge.repository import KnowledgeRepository
from argo.knowledge.service import KnowledgeService
from argo.memory.database import Database

app = typer.Typer(help="Knowledge Base commands")
console = Console()


def _service() -> KnowledgeService:
    settings = Settings()
    database = Database(settings.database_path)
    database.initialize()
    return KnowledgeService(KnowledgeRepository(database))


@app.command("import")
def import_document(path: Path) -> None:
    """Import a supported document into the knowledge base."""
    result = _service().import_file(path)

    table = Table(show_header=False, box=None)
    table.add_column(style="bold")
    table.add_column()
    table.add_row("Status", "duplicate" if result.duplicate else "imported")
    table.add_row("ID", str(result.item_id))
    table.add_row("Title", result.title)
    table.add_row("Type", result.file_type)
    table.add_row("Sections", str(result.section_count))
    table.add_row("Chunks", str(result.chunk_count))
    table.add_row("Characters", f"{result.character_count:,}")
    table.add_row("Hash", result.content_hash[:12])
    table.add_row("Elapsed", f"{result.elapsed_seconds:.3f}s")

    color = "yellow" if result.duplicate else "green"
    console.print(f"[{color}]Knowledge ingestion complete[/{color}]")
    console.print(table)


@app.command("list")
def list_documents() -> None:
    """List imported documents."""
    repository = _service().repository
    items = repository.list_items()

    if not items:
        console.print("[yellow]Knowledge base is empty.[/yellow]")
        return

    table = Table("ID", "Title", "Type", "Source", "Updated")
    for item in items:
        table.add_row(
            str(item.id),
            item.title,
            item.file_type or item.source_type.value,
            item.source_uri or "-",
            item.updated_at.isoformat(timespec="seconds") if item.updated_at else "-",
        )
    console.print(table)


@app.command("search")
def search(
    query: str,
    limit: int = typer.Option(10, "--limit", "-n", min=1),
    minimum_score: float = typer.Option(
        0.45,
        "--min-score",
        "-s",
        min=-1.0,
        max=1.0,
    ),
) -> None:
    """Search the knowledge base semantically."""
    results = _service().search_ranked(
        query=query,
        limit=limit,
        minimum_score=minimum_score,
    )

    if not results:
        console.print("[yellow]No sufficiently relevant results found.[/yellow]")
        return

    for result in results:
        chunk = result.chunk
        page = f" · Page {chunk.page_number}" if chunk.page_number else ""
        console.rule(
            f"Document {chunk.knowledge_item_id} · Chunk {chunk.chunk_index}"
            f"{page} · Score {result.score:.3f}"
        )
        console.print(chunk.content)


__all__ = ["app"]
