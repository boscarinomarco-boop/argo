from argo.chat.service import ChatService


class ChatSession:
    def __init__(
        self,
        service: ChatService,
        conversation_id: int,
    ) -> None:
        self._service = service
        self._conversation_id = conversation_id

    def ask(self, text: str) -> str:
        response = self._service.send_message(
            conversation_id=self._conversation_id,
            user_message=text,
        )

        return response.content
