"""Run against a local development server only. Creates persistent synthetic data."""

from datetime import datetime, timedelta, timezone
from getpass import getpass
import secrets
import httpx
from app.config import cfg


def run(password):
    api = "http://127.0.0.1:8000/api"
    domain = cfg["UNIVERSITY_DOMAIN"]

    def send(method, url, headers=None, data=None, expected=200):
        response = httpx.request(
            method, api + url, headers=headers, json=data, timeout=15, trust_env=False
        )
        print(method, url, response.status_code)
        if response.status_code != expected:
            raise SystemExit(
                "Unexpected response. Check the local server and credentials."
            )
        return response.json()

    def login(body):
        return {
            "Authorization": "Bearer "
            + send("POST", "/auth/login", data=body)["access_token"]
        }

    owner = login(dict(email="organizer@" + domain, password=password))
    start = (datetime.now(timezone(timedelta(hours=5))) + timedelta(days=7)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    window = dict(
        title="AITU Open Day",
        description="Campus tours",
        starts_at=start.isoformat(),
        ends_at=(start + timedelta(hours=2)).isoformat(),
    )
    event = send(
        "POST",
        "/events",
        owner,
        dict(
            **window, location="AITU", deadline=(start - timedelta(days=1)).isoformat()
        ),
        201,
    )
    path = f"/events/{event['id']}"
    role = send(
        "POST",
        path + "/roles",
        owner,
        dict(
            window,
            title="Guide",
            capacity=1,
            required_skills=[1],
            preferred_skills=[2],
            interest_ids=[1],
            experience_keyword="campus",
        ),
        201,
    )
    send("PATCH", path + "/publish", owner)
    volunteers = []
    for name, skills in [("Dana", [1, 2]), ("Sam", [1])]:
        account = dict(
            email=secrets.token_hex(8) + "@" + domain,
            password=secrets.token_urlsafe(20),
        )
        send("POST", "/auth/register", data=account, expected=201)
        v = login(account)
        volunteers.append(v)
        send(
            "PATCH",
            "/volunteers/me",
            v,
            dict(
                first_name=name,
                last_name="Demo",
                experience="Campus tour",
                skill_ids=skills,
                interest_ids=[1],
                availability=[
                    dict(day=start.isoweekday(), start_time="09:00", end_time="13:00")
                ],
            ),
        )
        send("GET", path + "/roles", v)
        send("POST", "/applications", v, dict(role_id=role["id"]), 201)
    r = f"/roles/{role['id']}"
    send("GET", r + "/applications", owner)
    ranked = send("GET", r + "/matches", owner)
    print("Pending applicants:", ranked)
    if [p["match_percentage"] for p in ranked] != [100, 70]:
        raise SystemExit("Unexpected ranking")
    for p, decision in zip(ranked, ["accepted", "rejected"]):
        send(
            "PATCH",
            f"/applications/{p['application_id']}/decision",
            owner,
            dict(status=decision),
        )
    for v, status in zip(volunteers, ["accepted", "rejected"]):
        item = send("GET", "/applications/me", v)[0]
        if item["status"] != status:
            raise SystemExit("Unexpected decision")
        print(item["role_title"], status)
    if send("GET", "/assignments/me", volunteers[0])[0]["id"] != role["id"]:
        raise SystemExit("Wrong assignment")
    print("Demo passed. Event", event["id"])


if __name__ == "__main__":
    run(getpass("Demo organizer password: "))
