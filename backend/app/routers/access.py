from fastapi import APIRouter, Depends

from app.security import require

router = APIRouter()


@router.get("/api/organizer/me")
def organizer(user=Depends(require("organizer"))):
    return user


@router.get("/api/admin/me")
def admin(user=Depends(require("admin"))):
    return user
