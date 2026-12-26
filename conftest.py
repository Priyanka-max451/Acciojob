import os
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from database import engine
from migrate import migrate
from seed import seed

schema = "test_" + uuid.uuid4().hex
admin = create_engine(os.environ["DATABASE_URL"], poolclass=NullPool)
os.environ["PGOPTIONS"] = f"-c search_path={schema}"


@pytest.fixture(scope="session", autouse=True)
def setup():
    with admin.begin() as conn:
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
    try:
        with engine.connect() as connection:
            assert (
                connection.exec_driver_sql("SELECT current_schema()").scalar() == schema
            )
        migrate()
        seed()
        yield
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
