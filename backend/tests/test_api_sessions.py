"""The same turn, seen from the HTTP API."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_orchestrator
from app.main import app
from tests.conftest import PASSED


@pytest.fixture
def client(orchestrator):
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator
    # No "with" block: the start-up code, which needs the real database, does not run.
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_full_turn_through_the_api(client, sandbox):
    sandbox.will_return(PASSED)

    created = client.post("/api/sessions", json={"learner_name": "Ada"})
    assert created.status_code == 201
    # The challenge is prepared in the background (in tests: right after the response).
    session = client.get(f"/api/sessions/{created.json()['id']}").json()
    assert session["state"] == "AwaitingSubmission"
    # What the learner must not see is never sent to the browser.
    assert "tests" not in session["challenge"]
    assert "reference_solution" not in session["challenge"]

    url = f"/api/sessions/{session['id']}"
    hinted = client.post(f"{url}/hints").json()
    assert len(hinted["challenge"]["hints_revealed"]) == 1

    submitted = client.post(f"{url}/submissions", json={"code": "x = 1"}, headers={"Idempotency-Key": "abcdefgh-1"})
    assert submitted.status_code == 202

    # In tests the background job runs right after the response.
    after = client.get(url).json()
    assert after["state"] == "ShowingFeedback"
    assert after["last_submission"]["status"] == "completed"
    assert after["last_submission"]["passed"] is True

    client.post(f"{url}/continue")
    continued = client.get(url).json()
    assert continued["state"] == "AwaitingSubmission"
    assert continued["objective"]["id"] == "conditionals"


def test_repeated_submission_with_same_key_is_accepted_once(client, sandbox):
    sandbox.will_return(PASSED)
    url = f"/api/sessions/{client.post('/api/sessions', json={'learner_name': 'Ada'}).json()['id']}"
    headers = {"Idempotency-Key": "abcdefgh-1"}

    assert client.post(f"{url}/submissions", json={"code": "x = 1"}, headers=headers).status_code == 202
    assert client.post(f"{url}/submissions", json={"code": "x = 1"}, headers=headers).status_code == 202
    assert len(sandbox.runs) == 1


def test_errors_are_reported_with_the_right_status(client):
    assert client.get("/api/sessions/unknown").status_code == 404
    assert client.post("/api/sessions", json={"learner_name": ""}).status_code == 422

    url = f"/api/sessions/{client.post('/api/sessions', json={'learner_name': 'Ada'}).json()['id']}"
    assert client.post(f"{url}/submissions", json={"code": "x = 1"}).status_code == 422  # missing Idempotency-Key
    assert client.post(f"{url}/continue").status_code == 409  # nothing to continue from yet
