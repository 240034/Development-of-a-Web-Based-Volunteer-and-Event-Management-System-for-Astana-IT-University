def test_application(demo):
    c, o, _, v, w, e, r, *_ = demo

    def submit():
        return c.post(
            "/api/applications", json={"role_id": int(r.split("/")[-1])}, headers=v
        )

    assert submit().status_code == 409
    c.patch(e + "/publish", headers=o)
    assert submit().json()["status"] == "pending"
    assert submit().status_code == 409
    assert c.get("/api/applications/me", headers=w).json() == []
    c.patch(e + "/cancel", headers=o)
    assert (
        c.get("/api/applications/me", headers=v).json()[0]["event_status"]
        == "cancelled"
    )
