from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ARGO_",
        env_file=".env",
        extra="ignore",
    )

    ollama_host: str = Field(
        default="http://localhost:11434",
    )

    ollama_model: str = Field(
        default="llama3.2:3b",
    )

    database_path: Path = Field(
        default=Path.home() / ".argo" / "argo.db",
    )


settings = Settings()
