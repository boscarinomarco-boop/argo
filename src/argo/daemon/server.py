from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from argo.application import Application


class DaemonService:
    """Expose a small, local-only API over the shared ARGO application."""

    def __init__(self, application: Application) -> None:
        self.application = application

    def health(self) -> dict[str, Any]:
        available, message = self.application.provider.status()
        return {
            "status": "ok",
            "ollama_available": available,
            "ollama_status": message,
            "model": self.application.provider.model,
            "keep_alive": self.application.provider.keep_alive,
            "warmup": self.application.provider.warmup_metadata,
            "database": str(self.application.database_path),
        }

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        message, conversation_id = self._resolve_chat(payload)
        response = self.application.chat.send_message(conversation_id, message)
        return {"conversation_id": conversation_id, "response": response.content}

    def chat_stream(self, payload: dict[str, Any]) -> Iterator[dict[str, Any]]:
        message, conversation_id = self._resolve_chat(payload)
        instruction_value = payload.get("response_instruction")
        if instruction_value is not None and not isinstance(instruction_value, str):
            raise ValueError("response_instruction deve essere una stringa o null.")

        yield {"type": "start", "conversation_id": conversation_id}
        for chunk in self.application.chat.stream_message(
            conversation_id,
            message,
            response_instruction=instruction_value,
        ):
            yield {"type": "chunk", "content": chunk}
        metrics = self.application.chat.last_stream_metrics
        if metrics:
            yield {"type": "metrics", "metrics": metrics}
        yield {"type": "done", "conversation_id": conversation_id}

    def _resolve_chat(self, payload: dict[str, Any]) -> tuple[str, int]:
        message = payload.get("message")
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Il campo message è obbligatorio.")
        conversation_value = payload.get("conversation_id")
        if conversation_value is None:
            conversation = self.application.conversations.create_conversation(
                title="Daemon session"
            )
        elif isinstance(conversation_value, int):
            conversation = self.application.conversations.get_conversation(conversation_value)
        else:
            raise ValueError("conversation_id deve essere un intero o null.")
        return message.strip(), conversation.id


class ArgoHTTPServer(HTTPServer):
    def __init__(self, address: tuple[str, int], service: DaemonService) -> None:
        self.service = service
        super().__init__(address, ArgoRequestHandler)


class ArgoRequestHandler(BaseHTTPRequestHandler):
    server: ArgoHTTPServer

    def do_GET(self) -> None:
        if self.path == "/health":
            self._write_json(HTTPStatus.OK, self.server.service.health())
            return
        self._write_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint non trovato."})

    def do_POST(self) -> None:
        try:
            payload = self._read_json()
            if self.path == "/chat":
                self._write_json(HTTPStatus.OK, self.server.service.chat(payload))
                return
            if self.path == "/chat/stream":
                self._write_ndjson(HTTPStatus.OK, self.server.service.chat_stream(payload))
                return
            if self.path == "/shutdown":
                self._write_json(HTTPStatus.OK, {"status": "stopping"})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            self._write_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint non trovato."})
        except (ValueError, json.JSONDecodeError) as error:
            self._write_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except Exception as error:
            self._write_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(error)})

    def log_message(self, format: str, *args: object) -> None:
        return

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        decoded = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(decoded, dict):
            raise ValueError("Il payload JSON deve essere un oggetto.")
        return decoded

    def _write_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status.value)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _write_ndjson(
        self,
        status: HTTPStatus,
        events: Iterator[dict[str, Any]],
    ) -> None:
        self.send_response(status.value)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            for event in events:
                body = (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")
                self.wfile.write(body)
                self.wfile.flush()
        except Exception as error:
            body = (
                json.dumps({"type": "error", "error": str(error)}, ensure_ascii=False) + "\n"
            ).encode("utf-8")
            self.wfile.write(body)
            self.wfile.flush()
