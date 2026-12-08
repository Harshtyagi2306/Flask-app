import os
from datetime import datetime, timezone

os.environ.update(DB_NAME="test", DB_USER="test", DB_PASSWORD="test")

import app as app_module


class FakeConnection:
    def __init__(self, result=None):
        self.result = result
        self.query = None
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, params=None):
        self.query = query
        self.params = params
        return self

    def fetchone(self):
        return self.result

    def fetchall(self):
        return self.result or []


def test_create_task_trims_title_and_uses_parameters(monkeypatch):
    expected = {"id": 1, "title": "Learn Compose", "completed": False,
                "created_at": datetime.now(timezone.utc)}
    connection = FakeConnection(expected)
    monkeypatch.setattr(app_module, "get_connection", lambda: connection)
    response = app_module.app.test_client().post(
        "/api/tasks", json={"title": "  Learn Compose  "}
    )
    assert response.status_code == 201
    assert connection.params == ("Learn Compose",)
    assert "%s" in connection.query


def test_create_task_rejects_empty_title():
    response = app_module.app.test_client().post("/api/tasks", json={"title": "  "})
    assert response.status_code == 400
    assert "empty" in response.get_json()["error"]


def test_update_requires_boolean():
    response = app_module.app.test_client().patch(
        "/api/tasks/1", json={"completed": "yes"}
    )
    assert response.status_code == 400


def test_missing_task_returns_404(monkeypatch):
    monkeypatch.setattr(app_module, "get_connection", lambda: FakeConnection(None))
    response = app_module.app.test_client().patch(
        "/api/tasks/999", json={"completed": True}
    )
    assert response.status_code == 404


def test_health_does_not_expose_database_details(monkeypatch):
    monkeypatch.setattr(app_module, "get_connection", lambda: FakeConnection({"?column?": 1}))
    response = app_module.app.test_client().get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"database": "reachable", "status": "ok"}

