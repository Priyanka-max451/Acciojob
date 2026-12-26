import os
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

url = os.environ["DATABASE_URL"]
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)
if not url.startswith("postgresql+psycopg://"):
    raise ValueError("DATABASE_URL requires PostgreSQL with psycopg")
engine = create_engine(
    url, pool_pre_ping=True, hide_parameters=True, connect_args={"connect_timeout": 5}
)


@contextmanager
def transaction():
    with Session(engine) as session, session.begin():

        def query(sql, **params):
            return session.execute(text(sql), params)

        yield query
