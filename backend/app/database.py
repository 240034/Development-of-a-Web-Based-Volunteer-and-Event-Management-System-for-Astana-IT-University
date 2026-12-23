from typing import Annotated

import psycopg
from fastapi import Depends
from psycopg.rows import dict_row

from app.config import cfg


def connection():
    with psycopg.connect(cfg["DATABASE_URL"], row_factory=dict_row) as db:
        yield db


DB = Annotated[psycopg.Connection, Depends(connection)]
