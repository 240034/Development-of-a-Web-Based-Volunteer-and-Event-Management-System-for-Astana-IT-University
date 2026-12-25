"""Local development only. Never promotes an existing account."""

from getpass import getpass
import psycopg
from app.security import hasher
from app.config import cfg
from app.schemas import Credentials

if __name__ == "__main__":
    email = "organizer@" + cfg["UNIVERSITY_DOMAIN"]
    print("Local organizer:", email)
    with psycopg.connect(cfg["DATABASE_URL"]) as db:
        if db.execute("SELECT 1 FROM users WHERE email=%s", (email,)).fetchone():
            raise SystemExit("Account already exists. Use its original password.")
        body = Credentials(
            email=email,
            password=getpass("Choose a demo password (10-128 characters): "),
        )
        uid = db.execute(
            "INSERT INTO users(email,password_hash,role) VALUES(%s,%s,'organizer') RETURNING id",
            (email, hasher.hash(body.password.get_secret_value())),
        ).fetchone()[0]
        db.execute("INSERT INTO organizer_profiles VALUES(%s,'AITU Demo')", (uid,))
