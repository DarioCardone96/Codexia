"""Tests for the health endpoint. The database check is replaced by a fake, so no database is needed."""

from fastapi.testclient import TestClient

from app.integrations.database import is_database_reachable
from app.main import app

client = TestClient(app)


def test_health_is_ok_when_database_is_up():
    app.dependency_overrides[is_database_reachable] = lambda: True
    try:
        response = client.get("/api/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["database"] == "up"


def test_health_is_degraded_when_database_is_down():
    app.dependency_overrides[is_database_reachable] = lambda: False
    try:
        response = client.get("/api/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["database"] == "down"
