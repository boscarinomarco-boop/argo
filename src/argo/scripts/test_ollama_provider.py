from argo.ai.models import (
    ChatMessage,
    ChatRequest,
    ChatRole,
)
from argo.ai.ollama_provider import OllamaProvider


def main() -> None:
    provider = OllamaProvider(
        model="qwen3:latest",
    )

    request = ChatRequest(
        messages=(
            ChatMessage(
                role=ChatRole.SYSTEM,
                content=("Sei ARGO, un assistente personale preciso e sintetico."),
            ),
            ChatMessage(
                role=ChatRole.USER,
                content="Presentati in una sola frase.",
            ),
        ),
        temperature=0.2,
    )

    response = provider.chat(request)

    print(response.message.content)
    print()
    print(f"Modello: {response.model}")
    print(f"Token input: {response.prompt_tokens}")
    print(f"Token output: {response.completion_tokens}")


if __name__ == "__main__":
    main()
