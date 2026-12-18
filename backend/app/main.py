"""Entry point of the Codexia backend."""

from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(
    title="Codexia API",
    description="Agentic game master for an adaptive serious game that teaches programming.",
    version="0.1.0",
)

app.include_router(health_router, prefix="/api")
