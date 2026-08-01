from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class DaemonClientError(RuntimeError):
    """Raised when the local daemon cannot satisfy a request."""


@dataclass(slots=True)
class DaemonClient:
    host: str = "127.0.0.1"
    port: int = 8765
    timeout: float = 120.0

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def chat(self, message: str, conversation_id: int | None = None) -> dict[str, Any]:
        return self._request(
            "POST",
            "/chat",
            {"message": message, "conversation_id": conversation_id},
        )

    def chat_stream(
        self,
        message: str,
        conversation_id: int | None = None,
        *,
        response_instruction: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        payload = {
            "message": message,
            "conversation_id": conversation_id,
            "response_instruction": response_instruction,
        }
        data = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}/chat/stream",
            data=data,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                for raw_line in response:
                    line = raw_line.decode("utf-8").strip()
                    if not line:
                        continue
                    decoded = json.loads(line)
                    if not isinstance(decoded, dict):
                        raise DaemonClientError("Evento streaming daemon non valido.")
                    if decoded.get("type") == "error":
                        raise DaemonClientError(str(decoded.get("error", "errore sconosciuto")))
                    yield decoded
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise DaemonClientError(f"Daemon HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError) as error:
            raise DaemonClientError(f"Daemon non raggiungibile: {error}") from error

    def shutdown(self) -> dict[str, Any]:
        return self._request("POST", "/shutdown", {})

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                decoded = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise DaemonClientError(f"Daemon HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError) as error:
            raise DaemonClientError(f"Daemon non raggiungibile: {error}") from error
        if not isinstance(decoded, dict):
            raise DaemonClientError("Risposta daemon non valida.")
        return decoded
