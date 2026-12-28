from fastapi import APIRouter
from app.database import DB
from app.routers.events import Owner, parent, roles, campus, ensure

router = APIRouter(prefix="/api", tags=["Matching"])


def rank(role, profile):
    skills = set(profile["skills"])
    if not profile["available"] or not set(role["required_skills"]) <= skills:
        return None
    keyword = role["experience_keyword"].casefold()
    factors = {}
    weights = {}
    for name, targets, values, weight in [
        ("skills", role["required_skills"] + role["preferred_skills"], skills, 60),
        ("interests", role["interest_ids"], profile["interests"], 25),
    ]:
        if targets:
            weights[name] = weight
            factors[name] = (
                weight * len(set(targets).intersection(values)) / len(targets)
            )
    if keyword:
        weights["experience"] = 15
        factors["experience"] = 15 if keyword in profile["experience"].casefold() else 0
    return dict(
        application_id=profile["id"],
        name=profile["name"],
        match_percentage=round(100 * sum(factors.values()) / sum(weights.values()), 1)
        if weights
        else 100,
        available=True,
        mandatory_skills_met=True,
        earned_points=factors,
        possible_points=weights,
    )


@router.get("/roles/{rid}/matches")
def matches(rid: int, db: DB, user: Owner):
    e = parent(db, rid, user)
    ensure(e["status"] == "published", "Event unavailable", 409)
    role = next(r for r in roles(e["id"], db, user) if r["id"] == rid)
    start, end = [role[key].astimezone(campus) for key in ("starts_at", "ends_at")]
    candidates = db.execute(
        """SELECT a.id,concat_ws(' ',p.first_name,p.last_name) name,p.experience,
    ARRAY(SELECT skill_id FROM volunteer_skills WHERE user_id=a.user_id) skills,
    ARRAY(SELECT interest_id FROM volunteer_interests WHERE user_id=a.user_id) interests,
    EXISTS (SELECT FROM availability WHERE user_id=a.user_id AND day=%s
       AND start_time<=%s AND end_time>=%s) available
    FROM applications a JOIN volunteer_profiles p USING(user_id) JOIN users u ON u.id=a.user_id
    WHERE role_id=%s AND a.status='pending' AND u.is_active""",
        (start.isoweekday(), start.time(), end.time(), rid),
    ).fetchall()
    results = [result for p in candidates if (result := rank(role, p)) is not None]
    return sorted(results, key=lambda x: (-x["match_percentage"], x["application_id"]))
