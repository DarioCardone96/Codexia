"""Endpoints of the game. They only translate HTTP to orchestrator calls: no game rules here."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, status

from app.api.dependencies import get_orchestrator
from app.api.schemas import SessionResponse, StartSessionRequest, SubmitCodeRequest
from app.orchestration.orchestrator import GameOrchestrator

router = APIRouter(prefix="/sessions", tags=["sessions"])

Orchestrator = Annotated[GameOrchestrator, Depends(get_orchestrator)]


def _session_response(orchestrator: GameOrchestrator, session_id: str) -> SessionResponse:
    return SessionResponse.model_validate(orchestrator.get_snapshot(session_id))


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def start_session(request: StartSessionRequest, background_tasks: BackgroundTasks, orchestrator: Orchestrator):
    """Create the session and answer immediately; story and challenge are prepared in the background
    (the AI agents can take several seconds). The client polls until the challenge is ready."""
    session_id = orchestrator.start_session(request.learner_name.strip(), prepare_now=False)
    background_tasks.add_task(orchestrator.prepare_challenge, session_id)
    return _session_response(orchestrator, session_id)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: str, orchestrator: Orchestrator):
    return _session_response(orchestrator, session_id)


@router.post("/{session_id}/hints", response_model=SessionResponse)
def request_hint(session_id: str, orchestrator: Orchestrator):
    orchestrator.request_hint(session_id)
    return _session_response(orchestrator, session_id)


@router.post("/{session_id}/submissions", response_model=SessionResponse, status_code=status.HTTP_202_ACCEPTED)
def submit_code(
    session_id: str,
    request: SubmitCodeRequest,
    background_tasks: BackgroundTasks,
    orchestrator: Orchestrator,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=64)],
):
    """Accept the code and answer immediately; the tests run in the background.

    The client then polls GET /sessions/{id} until the submission is no longer queued or running.
    """
    submission_id, created = orchestrator.submit(session_id, request.code, idempotency_key)
    if created:
        background_tasks.add_task(orchestrator.evaluate, submission_id)
    return _session_response(orchestrator, session_id)


@router.post("/{session_id}/continue", response_model=SessionResponse)
def continue_session(session_id: str, background_tasks: BackgroundTasks, orchestrator: Orchestrator):
    orchestrator.continue_session(session_id, prepare_now=False)
    background_tasks.add_task(orchestrator.prepare_challenge, session_id)
    return _session_response(orchestrator, session_id)
