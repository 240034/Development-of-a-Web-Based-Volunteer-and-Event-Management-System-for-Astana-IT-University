from fastapi import APIRouter
from app.database import DB
from app.schemas import Input
from app.security import Volunteer
from app.routers.events import ensure

router = APIRouter(prefix="/api", tags=["Applications"])


class Application(Input):
    role_id: int


def check_space(db, rid):
    ensure(
        db.execute("SELECT remaining FROM role_places WHERE id=%s", (rid,)).fetchone()[
            "remaining"
        ]
        > 0,
        "Role full",
        409,
    )


@router.post("/applications", status_code=201)
def apply(b: Application, db: DB, user: Volunteer):
    # Serialize with publication, cancellation and decisions on this event.
    e = db.execute(
        """SELECT e.status,e.deadline>clock_timestamp() AS open
    FROM events e JOIN event_roles r ON r.event_id=e.id WHERE r.id=%s FOR UPDATE OF e""",
        (b.role_id,),
    ).fetchone()
    ensure(
        e and e["status"] == "published" and e["open"], "Recruitment unavailable", 409
    )
    check_space(db, b.role_id)
    row = db.execute(
        """INSERT INTO applications(role_id,user_id) VALUES(%s,%s)
        ON CONFLICT DO NOTHING RETURNING *""",
        (b.role_id, user["id"]),
    ).fetchone()
    ensure(row, "Already applied", 409)
    return row


@router.get("/applications/me")
def mine(db: DB, user: Volunteer):
    return db.execute(
        """SELECT a.*,r.title role_title,e.title event_title,e.status event_status
    FROM applications a JOIN event_roles r ON r.id=a.role_id JOIN events e ON e.id=r.event_id
    WHERE a.user_id=%s ORDER BY a.id DESC""",
        (user["id"],),
    ).fetchall()
