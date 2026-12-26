from fastapi import APIRouter

from app.database import DB

router = APIRouter()


@router.get("/api/skills")
def skills(db: DB):
    return db.execute("SELECT * FROM skills ORDER BY id").fetchall()


@router.get("/api/interests")
def interests(db: DB):
    return db.execute("SELECT * FROM interests ORDER BY id").fetchall()
