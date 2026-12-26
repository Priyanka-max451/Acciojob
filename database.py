import os
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

url = os.getenv("DATABASE_URL", "")
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)
if url and not url.startswith("postgresql+psycopg://"):
    raise ValueError("DATABASE_URL requires PostgreSQL with psycopg")
serverless = os.getenv("VERCEL") == "1"
engine = (
    create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 10, "prepare_threshold": None}
        if serverless
        else {"connect_timeout": 5},
        **(
            {"pool_size": 2, "max_overflow": 3, "pool_recycle": 180}
            if serverless
            else {}
        ),
    )
    if url
    else None
)


@contextmanager
def transaction():
    if engine is None:
        raise RuntimeError("Database not configured")
    with Session(engine) as session, session.begin():

        def query(sql, **params):
            return session.execute(text(sql), params)

        yield query
