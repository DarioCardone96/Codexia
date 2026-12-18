"""Application settings, read from environment variables (see docker-compose.yml)."""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://codexia:codexia@localhost:5432/codexia"
    llm_provider: str = "mock"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    llm_timeout_seconds: float = 90.0
    sandbox_image: str = "codexia-sandbox:latest"
    sandbox_timeout_seconds: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()
