from datetime import time

from fastapi import APIRouter, HTTPException

from app.database import DB
from app.schemas import Profile
from app.security import Volunteer

router = APIRouter()


@router.get("/api/volunteers/me")
def profile(db: DB, user: Volunteer):
    uid = (user["id"],)
    row = db.execute(
        """SELECT first_name,last_name,bio,experience,
        ARRAY(SELECT skill_id FROM volunteer_skills WHERE user_id=p.user_id ORDER BY skill_id) skill_ids,
        ARRAY(SELECT interest_id FROM volunteer_interests WHERE user_id=p.user_id ORDER BY interest_id) interest_ids
        FROM volunteer_profiles p WHERE user_id=%s""",
        uid,
    ).fetchone()
    if not row:
        raise HTTPException(404, "Profile unavailable")
    row["availability"] = db.execute(
        """SELECT day,start_time,end_time FROM availability
        WHERE user_id=%s ORDER BY day,start_time""",
        uid,
    ).fetchall()
    row["completion"] = (
        sum(
            bool(row[k])
            for k in (
                "first_name",
                "last_name",
                "skill_ids",
                "interest_ids",
                "availability",
            )
        )
        * 20
    )
    return row


@router.patch("/api/volunteers/me")
def update(body: Profile, db: DB, user: Volunteer):
    uid = user["id"]
    db.execute(
        "SELECT user_id FROM volunteer_profiles WHERE user_id=%s FOR UPDATE", (uid,)
    )
    fields = body.model_fields_set
    for key in ("first_name", "last_name", "bio", "experience"):
        if key in fields:
            db.execute(
                f"UPDATE volunteer_profiles SET {key}=%s WHERE user_id=%s",
                (getattr(body, key).strip(), uid),
            )
    for key in ("skill", "interest"):
        if key + "_ids" in fields:
            ids = getattr(body, key + "_ids")
            allowed = {r["id"] for r in db.execute(f"SELECT id FROM {key}s")}
            if len(set(ids)) != len(ids) or not set(ids) <= allowed:
                raise HTTPException(422, f"Unknown or repeated {key}")
            db.execute(f"DELETE FROM volunteer_{key}s WHERE user_id=%s", (uid,))
            for item in ids:
                db.execute(f"INSERT INTO volunteer_{key}s VALUES(%s,%s)", (uid, item))
    if "availability" in fields:
        db.execute("DELETE FROM availability WHERE user_id=%s", (uid,))
        ends = {}
        for slot in sorted(body.availability, key=lambda s: (s.day, s.start_time)):
            if slot.start_time >= slot.end_time or slot.start_time < ends.get(
                slot.day, time.min
            ):
                raise HTTPException(422, "Invalid or overlapping time slots")
            ends[slot.day] = slot.end_time
            db.execute(
                "INSERT INTO availability VALUES(%s,%s,%s,%s)",
                (uid, slot.day, slot.start_time, slot.end_time),
            )
    return profile(db, user)
