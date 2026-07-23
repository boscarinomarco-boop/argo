import typer
from rich.console import Console
from rich.prompt import Prompt

from argo import APP_NAME, __version__
from argo.ai.provider import AIProviderError, OllamaProvider
from argo.core.config import get_settings

app = typer.Typer(
    help="ARGO Personal AI Operating System",
    no_args_is_help=True,
)

console = Console()


@app.callback()
def main() -> None:
    """ARGO command line interface."""


@app.command()
def doctor() -> None:
    """Check the basic ARGO installation."""

    settings = get_settings()

    console.print(f"[bold cyan]{APP_NAME}[/bold cyan] v{__version__}")
    console.print("[green]✓ CLI is working[/green]")
    console.print(f"[green]✓ Configured model: {settings.ollama_model}[/green]")


@app.command()
def chat() -> None:
    """Start an interactive conversation with the local model."""

    settings = get_settings()
    provider = OllamaProvider(
        model=settings.ollama_model,
        host=settings.ollama_host,
    )

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": (
                "You are ARGO, Marco's personal AI assistant. "
                "Reply in Italian unless the user requests another language."
            ),
        }
    ]

    console.print(
        f"[bold cyan]{APP_NAME}[/bold cyan] — modello: [bold]{settings.ollama_model}[/bold]"
    )
    console.print("Scrivi [bold]exit[/bold] per terminare.\n")

    while True:
        user_input = Prompt.ask("[bold green]Tu[/bold green]").strip()

        if user_input.lower() in {"exit", "quit", "esci"}:
            console.print("[cyan]Sessione terminata.[/cyan]")
            break

        if not user_input:
            continue

        messages.append(
            {
                "role": "user",
                "content": user_input,
            }
        )

        try:
            response = provider.chat(messages)
        except AIProviderError as exc:
            console.print(f"[bold red]Errore:[/bold red] {exc}")
            raise typer.Exit(code=1) from exc

        messages.append(
            {
                "role": "assistant",
                "content": response,
            }
        )

        console.print(f"\n[bold cyan]ARGO[/bold cyan]\n{response}\n")
