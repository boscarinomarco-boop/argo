from ollama import Client

from argo.ai.models import ChatMessage, ChatRequest, ChatResponse, ChatRole
from argo.ai.provider import AIProvider, AIProviderError
from argo.config import settings


class OllamaProvider(AIProvider):
    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
    ) -> None:
        self._model = model or settings.ollama_model
        self._client = Client(
            host=host or settings.ollama_host,
        )

    def chat(
        self,
        request: ChatRequest,
    ) -> ChatResponse:
        try:
            response = self._client.chat(
                model=self._model,
                messages=[
                    message.to_provider_dict()
                    for message in request.messages
                ],
                options={
                    "temperature": request.temperature
                    if request.temperature is not None
                    else 0.7
                },
            )
        except Exception as error:
            raise AIProviderError(
                f"Ollama request failed: {error}"
            ) from error

        raw_content = response.message.content
        content = raw_content.strip() if raw_content is not None else ""

        if not content:
            raise AIProviderError("Ollama returned an empty response.")

        return ChatResponse(
            message=ChatMessage(
                role=ChatRole.ASSISTANT,
                content=content,
            ),
            model=response.model or self._model,
            done=bool(response.done),
            prompt_tokens=response.prompt_eval_count,
            completion_tokens=response.eval_count,
            total_duration_ns=response.total_duration,
        )