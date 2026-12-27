"""Run the first production catalogue bootstrap inside the authenticated API runtime."""

from database import transaction
from migrate import migrate
from seed import seed


def bootstrap():
    migrate()
    with transaction() as query:
        count = query("SELECT count(*) FROM dishes").scalar()
    if count != 3000:
        seed()
