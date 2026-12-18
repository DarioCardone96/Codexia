"""Health endpoint: tells whether the backend and its dependencies are up."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.integrations.database import is_database_reachable

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["up", "down"]
    llm_provider: str


@router.get("/health", response_model=HealthResponse)
def health(
    database_ok: bool = Depends(is_database_reachable),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    return HealthResponse(
        status="ok" if database_ok else "degraded",
        database="up" if database_ok else "down",
        llm_provider=settings.llm_provider,
    )
