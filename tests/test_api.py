import pytest
from fastapi.testclient import TestClient

from app import main
from app.store import MemoryStore


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "store", MemoryStore())
    monkeypatch.delenv("API_KEY_FILE", raising=False)
    return TestClient(main.app)


def test_health(client):
    assert client.get("/healthz").status_code == 200


def test_create_update_delete(client):
    task = client.post("/tasks", json={"title": "Write runbook"}).json()
    url = f"/tasks/{task['id']}"

    assert client.patch(url, json={"done": True}).json()["done"] is True
    assert client.get("/tasks").json()[0]["title"] == "Write runbook"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_empty_title_is_rejected(client):
    assert client.post("/tasks", json={"title": ""}).status_code == 422


def test_api_key(client, monkeypatch, tmp_path):
    key_file = tmp_path / "api-key"
    key_file.write_text("my-key")
    monkeypatch.setenv("API_KEY_FILE", str(key_file))

    assert client.get("/tasks").status_code == 401
    assert client.get("/tasks", headers={"X-API-Key": "my-key"}).status_code == 200
