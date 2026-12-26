"""Serialized, transactional SQL migrations with immutable checksums."""

import hashlib
from pathlib import Path

from database import transaction


def migrate():
    with transaction() as q:
        q("SELECT pg_advisory_xact_lock(734122)")
        q(
            "CREATE TABLE IF NOT EXISTS migrations(version int PRIMARY KEY, checksum text NOT NULL)"
        )
        for version, file in enumerate(
            ["schema.sql", "integrity.sql", "threads.sql"], 1
        ):
            sql = Path(__file__).with_name(file).read_text(encoding="utf8")
            digest = hashlib.sha256(sql.encode()).hexdigest()
            old = q(
                "SELECT checksum FROM migrations WHERE version=:v", v=version
            ).scalar()
            if old and old != digest:
                raise ValueError("Applied migration changed")
            if not old:
                q(sql)
                q("INSERT INTO migrations VALUES (:v,:d)", v=version, d=digest)


if __name__ == "__main__":
    migrate()
