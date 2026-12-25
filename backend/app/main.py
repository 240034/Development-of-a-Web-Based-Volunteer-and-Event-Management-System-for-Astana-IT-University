from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import DB
from app.routers import (
    access,
    applications,
    auth,
    catalogs,
    decisions,
    events,
    matching,
    volunteers,
)

app = FastAPI(title="evma API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health")
def health(db: DB):
    db.execute("SELECT 1")
    return {"status": "ok", "database": "connected"}


app.include_router(auth.router)
app.include_router(access.router)
app.include_router(volunteers.router)
app.include_router(catalogs.router)

app.include_router(events.router)
app.include_router(applications.router)
app.include_router(decisions.router)
app.include_router(matching.router)
