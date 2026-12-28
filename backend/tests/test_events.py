def test_draft_and_permissions(demo):
    c, o, other, v, w, e, r, start, body, role = demo
    assert c.get(e, headers=v).status_code == 404
    assert c.post("/api/events", headers=v, json=body).status_code == 403
    assert c.patch(e + "/publish", headers=other).status_code == 403
    assert (
        c.patch(e, headers=o, json=dict(body, title="Updated")).json()["title"]
        == "Updated"
    )
    assert c.patch(r, headers=o, json=dict(role, capacity=0)).status_code == 422
    assert c.patch(r, headers=o, json=dict(role, title="Guide")).status_code == 200
    assert c.patch(e + "/publish", headers=o).status_code == 200
    assert c.get(e + "/roles", headers=v).json()[0]["title"] == "Guide"
    assert c.patch(e + "/cancel", headers=o).status_code == 200
    assert c.get(e, headers=v).status_code == 404
