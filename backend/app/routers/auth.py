from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException

from app.config import cfg, secret
from app.database import DB
from app.schemas import Credentials
from app.security import current, dummy, hasher

router = APIRouter()


@router.post("/api/auth/register", status_code=201)
def register(body: Credentials, db: DB):
    email = body.email.lower()
    if email.rsplit("@", 1)[1] != cfg["UNIVERSITY_DOMAIN"].lower():
        raise HTTPException(422, "Use your university email")
    user = db.execute(
        """INSERT INTO users(email,password_hash) VALUES(%s,%s)
        ON CONFLICT(email) DO NOTHING RETURNING id,email,role""",
        (email, hasher.hash(body.password.get_secret_value())),
    ).fetchone()
    if not user:
        raise HTTPException(409, "Email already registered")
    db.execute("INSERT INTO volunteer_profiles(user_id) VALUES(%s)", (user["id"],))
    return user


@router.post("/api/auth/login")
def login(body: Credentials, db: DB):
    user = db.execute(
        "SELECT * FROM users WHERE email=%s", (body.email.lower(),)
    ).fetchone()
    valid = hasher.verify(
        body.password.get_secret_value(), user["password_hash"] if user else dummy
    )
    if not valid or not user or not user["is_active"]:
        raise HTTPException(401, "Invalid credentials")
    token = jwt.encode(
        {
            "sub": str(user["id"]),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        secret,
        algorithm="HS256",
    )
    return {"access_token": token, "token_type": "bearer", "role": user["role"]}


@router.get("/api/auth/me")
def me(user=Depends(current)):
    return user
