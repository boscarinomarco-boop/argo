from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class DaemonConfig:
    host: str = "127.0.0.1"
    port: int = 8765
    runtime_dir: Path = Path.home() / ".local/share/argo/daemon"

    @property
    def pid_path(self) -> Path:
        return self.runtime_dir / "argo.pid"

    @property
    def log_path(self) -> Path:
        return self.runtime_dir / "argo.log"
