from argo.ai.models import ChatMessage, ChatRequest, ChatResponse, ChatRole
from argo.ai.provider import AIProvider


class MockAIProvider(AIProvider):
    """Fake AI provider used during development."""

    def chat(self, request: ChatRequest) -> ChatResponse:
        last_user = next(
            message for message in reversed(request.messages) if message.role == ChatRole.USER
        )

        return ChatResponse(
            message=ChatMessage(
                role=ChatRole.ASSISTANT,
                content=f"Echo: {last_user.content}",
            ),
            model="mock",
        )
