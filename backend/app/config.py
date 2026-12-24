"""Application settings, read from environment variables (see docker-compose.yml)."""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://codexia:codexia@localhost:5432/codexia"
    llm_provider: str = "mock"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "gemma3:4b"
    # Optional second model for the Italian texts (Game Master and Evaluator); empty = same model as above.
    # Two models are worth it only if both fit in the GPU memory together: otherwise every turn pays a model swap.
    ollama_text_model: str = ""
    llm_timeout_seconds: float = 90.0
    sandbox_image: str = "codexia-sandbox:latest"
    sandbox_timeout_seconds: int = 5
    teacher_key: str = "docente"  # demo value: set TEACHER_KEY in .env before letting real learners in


@lru_cache
def get_settings() -> Settings:
    return Settings()
