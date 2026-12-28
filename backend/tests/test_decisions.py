def test_decisions(live):
    c, o, other, v, w, e, r, *_ = live

    def apply(u):
        return c.post(
            "/api/applications", json={"role_id": int(r.split("/")[-1])}, headers=u
        )

    a, b = [f"/api/applications/{apply(u).json()['id']}/decision" for u in (v, w)]
    assert c.get(r + "/applications", headers=other).status_code == 403
    assert len(c.get(r + "/applications", headers=o).json()) == 2

    def decide(path, user, status="accepted"):
        return c.patch(path, headers=user, json=dict(status=status)).status_code

    assert decide(a, other) == 403
    assert decide(a, o) == 200
    assert decide(a, o, "rejected") == 409
    assert decide(b, o) == 409
    assert decide(b, o, "rejected") == 200
    assert c.get(e + "/roles", headers=v).json()[0]["remaining"] == 0
    assert c.get("/api/applications/me", headers=w).json()[0]["status"] == "rejected"
    assert len(c.get("/api/assignments/me", headers=v).json()) == 1
    c.patch(e + "/cancel", headers=o)
    assert c.get("/api/assignments/me", headers=v).json() == []
