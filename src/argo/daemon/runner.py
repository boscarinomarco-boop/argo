from __future__ import annotations

import argparse
from pathlib import Path

from argo.ai.provider import AIProviderError
from argo.application import create_application
from argo.config import settings
from argo.daemon.server import ArgoHTTPServer, DaemonService


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--ollama-host", required=True)
    arguments = parser.parse_args()

    application = create_application(
        database_path=arguments.database,
        model=arguments.model,
        host=arguments.ollama_host,
    )
    if settings.ollama_warmup:
        try:
            application.provider.warm_up()
        except AIProviderError as error:
            print(f"Warm-up Ollama non riuscito: {error}", flush=True)

    server = ArgoHTTPServer((arguments.host, arguments.port), DaemonService(application))
    try:
        server.serve_forever()
    finally:
        server.server_close()
        application.close()


if __name__ == "__main__":
    main()
