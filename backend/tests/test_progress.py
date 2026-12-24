"""ProgressObserver keeps the teacher's read model; the teacher endpoints expose it behind a key."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_audit_reader, get_orchestrator, get_progress_reader
from app.integrations.persistence.audit import AuditObserver, AuditReader
from app.integrations.persistence.progress import ProgressObserver, ProgressReader
from app.main import app
from tests.conftest import FAILED, PASSED


@pytest.fixture
def observed(orchestrator, db_factory):
    orchestrator._events.subscribe(ProgressObserver(db_factory))
    orchestrator._events.subscribe(AuditObserver(db_factory))
    return orchestrator


def play_first_floor(orchestrator, sandbox) -> str:
    """One hint, a wrong attempt, then the right one."""
    sandbox.will_return(FAILED, PASSED)
    session_id = orchestrator.start_session("Ada")
    orchestrator.request_hint(session_id)
    for key in ("key-0001", "key-0002"):
        submission_id, _ = orchestrator.submit(session_id, "code", key)
        orchestrator.evaluate(submission_id)
        orchestrator.continue_session(session_id)
    return session_id


def test_progress_follows_the_events_of_the_game(observed, sandbox, db_factory):
    session_id = play_first_floor(observed, sandbox)

    summary = ProgressReader(db_factory).session(session_id)
    first, second = summary["objectives"][0], summary["objectives"][1]
    assert (first["attempts"], first["hints_used"], first["solved"], first["highest_difficulty_solved"]) == (2, 1, True, 1)
    assert first["challenges_seen"] == 1  # "retry" keeps the same challenge
    assert (second["challenges_seen"], second["attempts"], second["solved"]) == (1, 0, False)
    assert summary["floor"] == 2 and summary["learner_name"] == "Ada"


def test_progress_is_only_a_side_reaction(orchestrator, sandbox, db_factory):
    # Without the observer the game works the same: the read model is simply empty.
    session_id = play_first_floor(orchestrator, sandbox)
    summary = ProgressReader(db_factory).session(session_id)
    assert summary["floor"] == 2
    assert all(objective["attempts"] == 0 for objective in summary["objectives"])


@pytest.fixture
def client(observed, db_factory):
    app.dependency_overrides[get_orchestrator] = lambda: observed
    app.dependency_overrides[get_progress_reader] = lambda: ProgressReader(db_factory)
    app.dependency_overrides[get_audit_reader] = lambda: AuditReader(db_factory)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_teacher_endpoints_need_the_key(client):
    assert client.get("/api/teacher/sessions").status_code == 401
    assert client.get("/api/teacher/sessions", headers={"X-Teacher-Key": "wrong"}).status_code == 401
    assert client.get("/api/teacher/sessions", headers={"X-Teacher-Key": "docente"}).status_code == 200


def test_teacher_sees_progress_and_audit_trail(client, observed, sandbox):
    session_id = play_first_floor(observed, sandbox)
    key = {"X-Teacher-Key": "docente"}

    listed = client.get("/api/teacher/sessions", headers=key).json()
    assert [item["session_id"] for item in listed] == [session_id]
    assert listed[0]["objectives"][0]["solved"] is True

    detail = client.get(f"/api/teacher/sessions/{session_id}", headers=key).json()
    assert [event["type"] for event in detail["events"]][:3] == ["SessionStarted", "ChallengePublished", "HintRevealed"]
    assert client.get("/api/teacher/sessions/unknown", headers=key).status_code == 404
