from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """ARGO runtime configuration."""

    app_name: str = "ARGO"
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3-cpu:latest"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ARGO_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return the cached ARGO configuration."""

    return Settings()
