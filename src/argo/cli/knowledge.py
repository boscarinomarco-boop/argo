from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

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

    repository = KnowledgeRepository(database)

    return KnowledgeService(repository)


@app.command("import")
def import_document(path: Path) -> None:
    """
    Import a text or markdown document into the knowledge base.
    """
    result = _service().import_file(path)

    if result.duplicate:
        console.print(
            f"[yellow]Document already present[/yellow] "
            f"(id={result.item_id})"
        )
        return

    console.print(
        f"[green]Imported[/green] id={result.item_id} "
        f"chunks={result.chunk_count}"
    )


@app.command("list")
def list_documents() -> None:
    """
    List imported documents.
    """
    repository = _service().repository
    items = repository.list_items()

    if not items:
        console.print(
            "[yellow]Knowledge base is empty.[/yellow]"
        )
        return

    for item in items:
        console.print(
            f"{item.id:>4}  {item.title}  "
            f"({item.source_type.value})"
        )


@app.command("search")
def search(
    query: str,
    limit: int = typer.Option(
        10,
        "--limit",
        "-n",
        min=1,
        help="Maximum number of results.",
    ),
    minimum_score: float = typer.Option(
        0.45,
        "--min-score",
        "-s",
        min=-1.0,
        max=1.0,
        help=(
            "Minimum cosine similarity required. "
            "Higher values return stricter results."
        ),
    ),
) -> None:
    """
    Search the knowledge base semantically.
    """
    results = _service().search_ranked(
        query=query,
        limit=limit,
        minimum_score=minimum_score,
    )

    if not results:
        console.print(
            "[yellow]No sufficiently relevant results found.[/yellow]"
        )
        console.print(
            f"[dim]Try lowering --min-score below "
            f"{minimum_score:.2f}.[/dim]"
        )
        return

    for result in results:
        chunk = result.chunk

        console.rule(
            f"Document {chunk.knowledge_item_id} "
            f"· Chunk {chunk.chunk_index} "
            f"· Score {result.score:.3f}"
        )
        console.print(chunk.content)


__all__ = ["app"]
