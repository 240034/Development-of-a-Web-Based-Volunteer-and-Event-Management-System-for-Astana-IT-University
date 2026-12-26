import secrets

import psycopg
from fastapi.testclient import TestClient

from app.config import cfg
from app.main import app

client = TestClient(app)
path = "/api/volunteers/me"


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
            assert client.get(path).status_code == 401
            assert (
                client.get("/api/auth/me", headers=headers).json()["role"]
                == "volunteer"
            )
            assert client.get("/api/admin/me", headers=headers).status_code == 403
            slot = dict(day=1, start_time="09:00", end_time="12:00")

            def patch(**data):
                return client.patch(path, headers=headers, json=data)

            assert (
                patch(
                    first_name="Test",
                    skill_ids=[1],
                    interest_ids=[1],
                    availability=[slot],
                ).status_code
                == 200
            )
            assert patch(first_name="Bad", availability=[slot, slot]).status_code == 422
            assert patch(user_id=2).status_code == 422
            assert patch(skill_ids=[-1]).status_code == 422
            saved = client.get(path, headers=headers).json()
            assert saved["first_name"] == "Test" and len(saved["availability"]) == 1
            assert saved["skill_ids"] == [1] and saved["interest_ids"] == [1]
            for role in ("admin", "organizer"):
                db.execute("UPDATE users SET role=%s WHERE id=%s", (role, uid))
                assert client.get(f"/api/{role}/me", headers=headers).status_code == 200
                assert client.get(path, headers=headers).status_code == 403
            db.execute("UPDATE users SET is_active=false WHERE id=%s", (uid,))
            assert client.get("/api/auth/me", headers=headers).status_code == 401
        finally:
            db.execute("DELETE FROM users WHERE id=%s AND email=%s", (uid, email))
