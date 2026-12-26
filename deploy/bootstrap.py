"""Initialize the linked production catalogue without logging the connection URL."""

import os
from urllib.parse import urlsplit


def main():
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        raise SystemExit("No DATABASE_URL on the API production project.")
    target = urlsplit(url)
    if not target.hostname or not target.hostname.endswith(".neon.tech"):
        raise SystemExit("Expected the project Neon connection.")
    try:
        from migrate import migrate
        from seed import audit, seed

        audit()
        migrate()
        seed()
    except Exception as exc:  # noqa: BLE001 - never print database connection details
        raise SystemExit(
            f"Database initialization failed ({type(exc).__name__})."
        ) from None


if __name__ == "__main__":
    main()
