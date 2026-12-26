from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from pwdlib import PasswordHash

from app.config import secret
from app.database import DB

hasher = PasswordHash.recommended()
dummy = hasher.hash("timing-placeholder")


def current(db: DB, auth=Depends(HTTPBearer(auto_error=False))):
    try:
        if not auth:
            raise ValueError()
        data = jwt.decode(
            auth.credentials,
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        uid = int(data["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "Missing or invalid token")
    user = db.execute(
        "SELECT id,email,role FROM users WHERE id=%s AND is_active", (uid,)
    ).fetchone()
    if not user:
        raise HTTPException(401, "Account unavailable")
    return user


def require(role):
    def check(user=Depends(current)):
        if user["role"] != role:
            raise HTTPException(403, "Insufficient permissions")
        return user

    return check


Volunteer = Annotated[dict, Depends(require("volunteer"))]
