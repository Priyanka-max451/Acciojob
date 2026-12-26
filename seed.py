"""Verify both official representations before writing any catalogue rows."""

import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

SHA = "c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f"
Rid = Annotated[str, Field(pattern=r"^R[0-9]{3}$")]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_min_length=1)
    name: str
    rating: float = Field(ge=0, le=5)


class Restaurant(Record):
    id: Rid
    city: str
    cuisine: str
    description: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    open_hours: str = Field(
        pattern=r"^([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d$"
    )
    is_open: bool
    price_band: int = Field(ge=1, le=4)


class Dish(Record):
    id: str = Field(pattern=r"^D[0-9]{4}$")
    restaurant_id: Rid
    veg_type: Literal["egg", "veg", "nonveg"]
    jain_friendly: bool
    spice_level: int = Field(ge=0, le=5)
    allergens: list[
        Literal["egg", "dairy", "gluten", "peanut", "tree_nut", "soy", "shellfish"]
    ]
    price: int = Field(gt=0)
    prep_minutes: int = Field(gt=0)


def read(z, name, model):
    base = "twiggy_genie_v1/" + name
    rows = json.loads(z.read(base + ".json"))
    other = csv.DictReader(io.StringIO(z.read(base + ".csv").decode()))
    result = {}
    for i, (row, copy) in enumerate(zip(rows, other, strict=True), 1):
        try:
            model.model_validate(row)
        except ValidationError as e:
            raise ValueError(f"{name} row {i}: {e}") from e
        if row["id"] in result:
            raise ValueError(f"duplicate {name} id at row {i}")
        if {
            k: ";".join(v) if isinstance(v, list) else str(v) for k, v in row.items()
        } != copy:
            raise ValueError(f"CSV mismatch in {name} row {i}")
        result[row["id"]] = row
    return result


def audit(path="dataset.zip"):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError(
            "Unexpected archive checksum. Review new version before accepting."
        )
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        r = read(z, "restaurants", Restaurant)
        d = read(z, "dishes", Dish)
    if len(r) != 120 or Counter(x["restaurant_id"] for x in d.values()) != {
        k: 25 for k in r
    }:
        raise ValueError("Unexpected restaurant count, orphan dish or incomplete menu")
    return r, d


def seed(path="dataset.zip"):
    from psycopg.types.json import Jsonb

    from database import engine

    r, d = audit(path)
    with engine.begin() as connection:
        with connection.connection.cursor() as c:
            c.execute("SELECT pg_advisory_xact_lock(734122)")
            c.executemany(
                """INSERT INTO restaurants VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT(id) DO NOTHING""",
                [
                    (
                        x["id"],
                        x["name"],
                        x["city"],
                        [x["cuisine"]],
                        x["rating"],
                        x["lat"],
                        x["lng"],
                        *x["open_hours"].split("-"),
                        x["is_open"],
                        Jsonb(x),
                    )
                    for x in r.values()
                ],
            )
            c.executemany(
                """INSERT INTO dishes VALUES (%s,%s,%s,%s,%s,%s,%s,%s,true,true,%s)
                ON CONFLICT(id) DO NOTHING""",
                [
                    (
                        x["id"],
                        x["restaurant_id"],
                        x["name"],
                        x["price"],
                        x["veg_type"],
                        x["jain_friendly"],
                        str(x["spice_level"]),
                        x["prep_minutes"],
                        Jsonb(x),
                    )
                    for x in d.values()
                ],
            )
            c.executemany(
                "INSERT INTO dish_allergens VALUES (%s,%s) ON CONFLICT DO NOTHING",
                [(x["id"], a) for x in d.values() for a in x["allergens"]],
            )
            for table, expected in [("restaurants", r), ("dishes", d)]:
                c.execute(f"SELECT id,source FROM {table}")
                if dict(c.fetchall()) != expected:
                    raise ValueError(f"{table} source conflict")
            print("Verified", len(r), "restaurants and", len(d), "dishes")


if __name__ == "__main__":
    if "--audit" in sys.argv:
        r, d = audit()
        print(len(r), len(d), Counter(x["rating"] for x in d.values()))
    else:
        seed()
