from app.routers.matching import rank


def test_ranking(live):
    c, o, other, v, w, e, r, start, *_ = live

    def scores():
        return [x["match_percentage"] for x in c.get(r + "/matches", headers=o).json()]

    assert c.get(r + "/matches", headers=other).status_code == 403
    for u in (v, w):
        c.post("/api/applications", headers=u, json=dict(role_id=int(r.split("/")[-1])))
    assert scores() == []
    for u, skills in [(v, [1]), (w, [1, 2])]:
        assert (
            c.patch(
                "/api/volunteers/me",
                headers=u,
                json=dict(
                    skill_ids=skills,
                    interest_ids=[1],
                    experience="Campus",
                    availability=[
                        dict(
                            day=start.isoweekday(), start_time="10:00", end_time="12:00"
                        )
                    ],
                ),
            ).status_code
            == 200
        )
    assert scores() == [100, 70]
    c.patch("/api/volunteers/me", headers=w, json=dict(skill_ids=[2]))
    assert scores() == [70]
    c.patch("/api/volunteers/me", headers=v, json=dict(availability=[]))
    assert scores() == []


def test_score():
    role = dict(
        required_skills=[1],
        preferred_skills=[],
        interest_ids=[2],
        experience_keyword="guide",
    )
    p = dict(
        id=1, name="Volunteer", skills=[1], interests=[2], experience="", available=True
    )
    assert rank(role, p)["match_percentage"] == 85
    assert rank(role, dict(p, available=False)) is None
    assert rank(role, dict(p, skills=[])) is None
