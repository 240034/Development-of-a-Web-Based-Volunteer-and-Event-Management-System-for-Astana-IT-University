"""Initialize a new dedicated local database. Never use the admin password in the API."""

import secrets
from getpass import getpass
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg import sql

root = Path(__file__).resolve().parents[1]
config = root / ".env"


def setup(port=5432):
    if not config.exists():
        password = secrets.token_urlsafe(32)
        with psycopg.connect(
            host="127.0.0.1",
            port=port,
            dbname="postgres",
            user="postgres",
            password=getpass("Local PostgreSQL password for postgres: "),
            autocommit=True,
        ) as admin:
            if (
                admin.execute(
                    "SELECT 1 FROM pg_database WHERE datname='evma_sprint'"
                ).fetchone()
                or admin.execute(
                    "SELECT 1 FROM pg_roles WHERE rolname='evma_local'"
                ).fetchone()
            ):
                raise SystemExit(
                    "Existing evma_sprint database or evma_local account. Restore the original .env before continuing."
                )
            admin.execute(
                sql.SQL("CREATE ROLE evma_local LOGIN PASSWORD {}").format(
                    sql.Literal(password)
                )
            )
            admin.execute("CREATE DATABASE evma_sprint OWNER evma_local")
        with config.open("x", encoding="utf8") as out:
            out.write(
                f"DATABASE_URL=postgresql://evma_local:{password}@127.0.0.1:{port}/evma_sprint\n"
                f"JWT_SECRET={secrets.token_urlsafe(48)}\nUNIVERSITY_DOMAIN=astanait.edu.kz\n"
            )
    with psycopg.connect(dotenv_values(config)["DATABASE_URL"]) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS schema_versions(version text PRIMARY KEY)"
        )
        for script in sorted((root / "migrations").glob("[0-9][0-9][0-9]_*.sql")):
            if not db.execute(
                "SELECT 1 FROM schema_versions WHERE version=%s", (script.name,)
            ).fetchone():
                db.execute(script.read_text(encoding="utf8"))
                db.execute("INSERT INTO schema_versions VALUES(%s)", (script.name,))
                print("Applied", script.name)
        print(
            "Database connected. Skills:",
            db.execute("SELECT count(*) FROM skills").fetchone()[0],
        )


if __name__ == "__main__":
    setup()
