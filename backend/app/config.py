from pathlib import Path

from dotenv import dotenv_values

cfg = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
secret = cfg["JWT_SECRET"]
if not secret or len(secret) < 32:
    raise RuntimeError("Missing JWT secret")
