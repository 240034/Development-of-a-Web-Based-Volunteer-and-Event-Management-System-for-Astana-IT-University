from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_database():
    assert client.get("/health").json()["database"] == "connected"
    assert len(client.get("/api/skills").json()) >= 7
    assert len(client.get("/api/interests").json()) >= 5
