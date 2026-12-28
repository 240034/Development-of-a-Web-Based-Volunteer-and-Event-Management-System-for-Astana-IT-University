from app.security import Volunteer
from typing import Literal
from datetime import datetime, timezone
from fastapi import APIRouter
from app.database import DB
from app.schemas import Input
from app.routers.applications import check_space
from app.routers.events import ensure, parent, Owner

router = APIRouter(prefix="/api", tags=["Decisions"])


class Decision(Input):
    status: Literal["accepted", "rejected"]


@router.get("/roles/{rid}/applications")
def review(rid: int, db: DB, user: Owner):
    parent(db, rid, user)
    return db.execute(
        """SELECT a.*,p.first_name,p.last_name,p.experience FROM applications a
    JOIN volunteer_profiles p USING(user_id) WHERE role_id=%s ORDER BY a.id""",
        (rid,),
    ).fetchall()


@router.patch("/applications/{aid}/decision")
def decide(aid: int, b: Decision, db: DB, user: Owner):
    row = db.execute("SELECT role_id FROM applications WHERE id=%s", (aid,)).fetchone()
    ensure(row, "Missing application", 404)
    rid = row["role_id"]
    e = parent(db, rid, user)
    ensure(
        e["status"] == "published" and e["starts_at"] > datetime.now(timezone.utc),
        "Event unavailable",
        409,
    )
    if b.status == "accepted":
        check_space(db, rid)
    updated = db.execute(
        """UPDATE applications SET status=%s,decided_by=%s,decided_at=now()
    WHERE id=%s AND status='pending' RETURNING *""",
        (b.status, user["id"], aid),
    ).fetchone()
    ensure(updated, "Already decided", 409)
    return updated


@router.get("/assignments/me")
def assignments(db: DB, user: Volunteer):
    return db.execute(
        """SELECT a.id application_id,r.*,e.title event_title,e.location FROM applications a
    JOIN event_roles r ON r.id=a.role_id JOIN events e ON e.id=r.event_id
    WHERE a.user_id=%s AND a.status='accepted' AND e.status='published' ORDER BY r.starts_at""",
        (user["id"],),
    ).fetchall()
