import secrets

import psycopg
from fastapi.testclient import TestClient

from app.config import cfg
from app.main import app

client = TestClient(app)


def test_database():
    assert client.get("/health").json()["database"] == "connected"
    assert len(client.get("/api/skills").json()) >= 7
    assert len(client.get("/api/interests").json()) >= 5


def test_volunteer_workflow():
    email = secrets.token_hex(12) + "@" + cfg["UNIVERSITY_DOMAIN"]
    body = {"email": email, "password": secrets.token_urlsafe(18)}
    register = "/api/auth/register"
    login = "/api/auth/login"
    assert client.post(register, json={**body, "role": "admin"}).status_code == 422
    result = client.post(register, json=body)
    assert result.status_code == 201
    uid = result.json()["id"]
    with psycopg.connect(cfg["DATABASE_URL"], autocommit=True) as db:
        try:
            assert client.post(register, json=body).status_code == 409
            assert (
                client.post(
                    login, json={**body, "password": "invalid-password"}
                ).status_code
                == 401
            )
            token = client.post(login, json=body).json()["access_token"]
            headers = {"Authorization": "Bearer " + token}
            assert client.get("/api/auth/me").status_code == 401
            assert (
                client.get("/api/auth/me", headers=headers).json()["role"]
                == "volunteer"
            )
            assert client.get("/api/admin/me", headers=headers).status_code == 403
        finally:
            db.execute("DELETE FROM users WHERE id=%s AND email=%s", (uid, email))
