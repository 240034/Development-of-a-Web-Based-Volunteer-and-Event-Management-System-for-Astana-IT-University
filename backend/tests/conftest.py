import secrets
from datetime import datetime, timedelta
import jwt, pytest, psycopg
from psycopg.rows import dict_row
from fastapi.testclient import TestClient
from app.main import app
from app.database import connection
from app.config import cfg, secret
from app.routers.events import campus


@pytest.fixture
def demo():
    with psycopg.connect(cfg["DATABASE_URL"], row_factory=dict_row) as db:

        def session():
            with db.transaction():
                yield db

        app.dependency_overrides[connection] = session

        def account(role):
            uid = db.execute(
                "INSERT INTO users(email,password_hash,role) VALUES(%s,'disabled',%s) RETURNING id",
                (secrets.token_hex(12), role),
            ).fetchone()["id"]
            if role == "organizer":
                db.execute("INSERT INTO organizer_profiles VALUES(%s,'Demo')", (uid,))
            else:
                db.execute("INSERT INTO volunteer_profiles(user_id) VALUES(%s)", (uid,))
            return {
                "Authorization": "Bearer "
                + jwt.encode(
                    {"sub": str(uid), "exp": datetime.now(campus) + timedelta(hours=1)},
                    secret,
                    algorithm="HS256",
                )
            }

        try:
            c = TestClient(app)
            o, other, v, w = [
                account(r) for r in ["organizer", "organizer", "volunteer", "volunteer"]
            ]
            start = (datetime.now(campus) + timedelta(days=7)).replace(
                hour=10, minute=0, second=0, microsecond=0
            )
            window = dict(
                title="AITU Open Day",
                description="Welcome guests",
                starts_at=start.isoformat(),
                ends_at=(start + timedelta(hours=2)).isoformat(),
            )
            body = dict(
                **window,
                deadline=(start - timedelta(days=1)).isoformat(),
                location="AITU",
            )
            eid = c.post("/api/events", headers=o, json=body).json()["id"]
            e = f"/api/events/{eid}"
            role = dict(
                **window,
                capacity=1,
                required_skills=[1],
                preferred_skills=[2],
                interest_ids=[1],
                experience_keyword="campus",
            )
            rid = c.post(e + "/roles", headers=o, json=role).json()["id"]
            yield c, o, other, v, w, e, f"/api/roles/{rid}", start, body, role
        finally:
            app.dependency_overrides.pop(connection)
            db.rollback()


@pytest.fixture
def live(demo):
    c, o, _, _, _, e, *_ = demo
    assert c.patch(e + "/publish", headers=o).status_code == 200
    return demo
