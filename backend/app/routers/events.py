from datetime import datetime, timezone, timedelta
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, Field, StringConstraints
from app.database import DB
from app.schemas import Input
from app.security import require, current

router = APIRouter(prefix="/api", tags=["Events"])
Owner = Annotated[dict, Depends(require("organizer"))]
User = Annotated[dict, Depends(current)]
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)
]
campus = timezone(timedelta(hours=5))


class Window(Input):
    title: Text
    description: Text
    starts_at: AwareDatetime
    ends_at: AwareDatetime


class Event(Window):
    location: Text
    deadline: AwareDatetime


class Role(Window):
    capacity: int = Field(ge=1, le=100000)
    required_skills: list[int] = []
    preferred_skills: list[int] = []
    interest_ids: list[int] = []
    experience_keyword: str = Field(default="", max_length=80)


def ensure(condition, message, code=422):
    if not condition:
        raise HTTPException(code, message)


def event(db, eid, user, write=False):
    row = db.execute(
        "SELECT * FROM events WHERE id=%s" + (" FOR UPDATE" if write else ""), (eid,)
    ).fetchone()
    ensure(row, "Event missing", 404)
    if write:
        ensure(row["owner_id"] == user["id"], "Owner only", 403)
    else:
        ensure(
            row["owner_id"] == user["id"] or row["status"] == "published",
            "Event missing",
            404,
        )
    return row


@router.get("/events")
def listing(db: DB, user: User):
    return db.execute(
        "SELECT * FROM events WHERE status='published' OR owner_id=%s ORDER BY starts_at,id",
        (user["id"],),
    ).fetchall()


@router.get("/events/{eid}")
def detail(eid: int, db: DB, user: User):
    return event(db, eid, user)


def dates(b):
    ensure(
        datetime.now(timezone.utc) < b.deadline <= b.starts_at < b.ends_at,
        "Check deadline and event dates",
    )


@router.post("/events", status_code=201)
def create(b: Event, db: DB, user: Owner):
    dates(b)
    return db.execute(
        """INSERT INTO events(owner_id,title,description,location,starts_at,ends_at,deadline)
    VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
        (
            user["id"],
            b.title,
            b.description,
            b.location,
            b.starts_at,
            b.ends_at,
            b.deadline,
        ),
    ).fetchone()


@router.patch("/events/{eid}")
def edit(eid: int, b: Event, db: DB, user: Owner):
    row = event(db, eid, user, True)
    ensure(row["status"] != "cancelled", "Cancelled", 409)
    dates(b)
    ensure(
        not db.execute(
            "SELECT 1 FROM event_roles WHERE event_id=%s AND (starts_at<%s OR ends_at>%s)",
            (eid, b.starts_at, b.ends_at),
        ).fetchone(),
        "Existing role outside event",
    )
    return db.execute(
        """UPDATE events SET title=%s,description=%s,location=%s,starts_at=%s,ends_at=%s,deadline=%s WHERE id=%s RETURNING *""",
        (b.title, b.description, b.location, b.starts_at, b.ends_at, b.deadline, eid),
    ).fetchone()


@router.patch("/events/{eid}/publish")
def publish(eid: int, db: DB, user: Owner):
    row = event(db, eid, user, True)
    ensure(
        row["status"] == "draft" and row["deadline"] > datetime.now(timezone.utc),
        "Draft with open recruitment required",
        409,
    )
    ensure(
        db.execute("SELECT 1 FROM event_roles WHERE event_id=%s", (eid,)).fetchone(),
        "Add a role first",
        409,
    )
    return db.execute(
        "UPDATE events SET status='published' WHERE id=%s RETURNING *", (eid,)
    ).fetchone()


@router.patch("/events/{eid}/cancel")
def cancel(eid: int, db: DB, user: Owner):
    event(db, eid, user, True)
    return db.execute(
        "UPDATE events SET status='cancelled' WHERE id=%s RETURNING *", (eid,)
    ).fetchone()


def save(db, e, b, rid=None):
    ensure(e["status"] == "draft", "Edit roles before publishing", 409)
    ensure(
        e["starts_at"] <= b.starts_at < b.ends_at <= e["ends_at"], "Role outside event"
    )
    ensure(
        b.starts_at.astimezone(campus).date() == b.ends_at.astimezone(campus).date(),
        "Use single-day roles",
    )
    skills = b.required_skills + b.preferred_skills
    for ids, table in [(skills, "skills"), (b.interest_ids, "interests")]:
        allowed = {r["id"] for r in db.execute(f"SELECT id FROM {table}")}
        ensure(
            len(ids) == len(set(ids)) and set(ids) <= allowed,
            "Unknown or repeated catalog ID",
        )
    args = (
        b.title,
        b.description,
        b.starts_at,
        b.ends_at,
        b.capacity,
        b.experience_keyword.strip(),
    )
    if rid is None:
        rid = db.execute(
            """INSERT INTO event_roles(title,description,starts_at,ends_at,capacity,experience_keyword,event_id)
            VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            args + (e["id"],),
        ).fetchone()["id"]
    else:
        db.execute(
            "UPDATE event_roles SET title=%s,description=%s,starts_at=%s,ends_at=%s,capacity=%s,experience_keyword=%s WHERE id=%s",
            args + (rid,),
        )
        db.execute("DELETE FROM role_skills WHERE role_id=%s", (rid,))
        db.execute("DELETE FROM role_interests WHERE role_id=%s", (rid,))
    for key in skills:
        db.execute(
            "INSERT INTO role_skills VALUES(%s,%s,%s)",
            (rid, key, key in b.required_skills),
        )
    for key in b.interest_ids:
        db.execute("INSERT INTO role_interests VALUES(%s,%s)", (rid, key))
    return dict(id=rid, event_id=e["id"], **b.model_dump())


def parent(db, rid, user, write=True):
    role = db.execute("SELECT event_id FROM event_roles WHERE id=%s", (rid,)).fetchone()
    ensure(role, "Role missing", 404)
    return event(db, role["event_id"], user, write)


@router.post("/events/{eid}/roles", status_code=201)
def add_role(eid: int, b: Role, db: DB, user: Owner):
    return save(db, event(db, eid, user, True), b)


@router.patch("/roles/{rid}")
def edit_role(rid: int, b: Role, db: DB, user: Owner):
    return save(db, parent(db, rid, user), b, rid)


@router.get("/events/{eid}/roles")
def roles(eid: int, db: DB, user: User):
    event(db, eid, user)
    return db.execute(
        """SELECT r.*, (SELECT remaining FROM role_places WHERE id=r.id) remaining,
    ARRAY(SELECT skill_id FROM role_skills WHERE role_id=r.id AND mandatory) required_skills,
    ARRAY(SELECT skill_id FROM role_skills WHERE role_id=r.id AND NOT mandatory) preferred_skills,
    ARRAY(SELECT interest_id FROM role_interests WHERE role_id=r.id) interest_ids
    FROM event_roles r WHERE event_id=%s ORDER BY id""",
        (eid,),
    ).fetchall()
