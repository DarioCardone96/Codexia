"""Endpoints of the teacher view: learners' progress and how each piece of content was produced.

Read-only, and protected by a shared key (header X-Teacher-Key, configured with TEACHER_KEY):
learners must not be able to read each other's sessions.
"""

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.api.dependencies import get_audit_reader, get_progress_reader
from app.config import Settings, get_settings
from app.integrations.persistence.audit import AuditReader
from app.integrations.persistence.progress import ProgressReader
from app.integrations.persistence.repositories import RecordNotFound


def require_teacher(
    settings: Annotated[Settings, Depends(get_settings)],
    x_teacher_key: Annotated[str | None, Header()] = None,
) -> None:
    # compare_digest takes the same time whether the key is almost right or completely wrong.
    if not x_teacher_key or not secrets.compare_digest(x_teacher_key.encode(), settings.teacher_key.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "teacher key missing or wrong")


router = APIRouter(prefix="/teacher", tags=["teacher"], dependencies=[Depends(require_teacher)])


@router.get("/sessions")
def sessions(reader: Annotated[ProgressReader, Depends(get_progress_reader)]) -> list[dict]:
    """The most recent sessions with the progress on each floor of the tower."""
    return reader.overview()


@router.get("/sessions/{session_id}")
def session_detail(
    session_id: str,
    progress: Annotated[ProgressReader, Depends(get_progress_reader)],
    audit: Annotated[AuditReader, Depends(get_audit_reader)],
) -> dict:
    """One session: progress, game events and every exchange with the AI agents (which guardrail
    rejected an output, when the fallback was used, how long the model took)."""
    summary = progress.session(session_id)
    if summary is None:
        raise RecordNotFound(f"session {session_id} not found")
    return {**summary, **audit.session_trail(session_id)}
