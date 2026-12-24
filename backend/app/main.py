"""Entry point of the Codexia backend."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.dependencies import get_orchestrator
from app.api.audit import router as audit_router
from app.api.health import router as health_router
from app.api.sessions import router as sessions_router
from app.api.teacher import router as teacher_router
from app.domain.session_state import InvalidTransition
from app.integrations.database import create_tables
from app.integrations.persistence.repositories import RecordNotFound


# Audit and event records are written as JSON lines on the standard log.
logging.basicConfig(level=logging.INFO, format="%(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    get_orchestrator().recover_interrupted_work()
    yield


app = FastAPI(
    title="Codexia API",
    description="Agentic game master for an adaptive serious game that teaches programming.",
    version="0.3.0",
    lifespan=lifespan,
)

app.include_router(health_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")
app.include_router(audit_router, prefix="/api")
app.include_router(teacher_router, prefix="/api")


@app.exception_handler(RecordNotFound)
def handle_not_found(request: Request, error: RecordNotFound) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)})


@app.exception_handler(InvalidTransition)
def handle_invalid_transition(request: Request, error: InvalidTransition) -> JSONResponse:
    # 409 Conflict: the request is well formed, but not allowed in the current state of the game.
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)})
