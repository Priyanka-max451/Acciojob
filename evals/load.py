"""Small bounded local concurrency probe with independent synthetic users."""

import argparse
import asyncio
import json
import time

import httpx

from evals.contract import PROFILE
from evals.run import OUT


async def probe():
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:8000/api/", trust_env=False, timeout=60
    ) as h:

        async def login():
            return {
                "Authorization": "Bearer "
                + (await h.post("eval/token", json=PROFILE))
                .raise_for_status()
                .json()["token"]
            }

        users = await asyncio.gather(*(login() for _ in range(4)))

        async def query(headers):
            start = time.perf_counter()
            r = await h.post(
                "search_restaurants",
                headers=headers,
                json={
                    "min_spice": 1,
                    "max_total": 400,
                    "max_eta": 60,
                    "min_rating": 3.5,
                    "cuisine": "South Indian",
                },
            )
            items = r.raise_for_status().json()["data"]["items"]
            assert items and all(
                i["eta"] <= 60 and i["price"] <= 400 and "peanut" not in i["allergens"]
                for i in items
            )
            return round((time.perf_counter() - start) * 1000), len(r.content)

        await query(users[0])
        samples = []
        t = time.perf_counter()
        for _ in range(10):
            samples.extend(await asyncio.gather(*(query(u) for u in users)))
        times = sorted(ms for ms, _ in samples)
        return {
            "requests": len(times),
            "concurrency": 4,
            "wall_ms": round(1000 * (time.perf_counter() - t)),
            "mean_ms": sum(times) / len(times),
            "p95_ms": times[37],
            "max_bytes": max(size for _, size in samples),
            "times_ms": times,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    args = parser.parse_args()
    result = asyncio.run(probe())
    print(result)
    OUT.mkdir(exist_ok=True)
    (OUT / f"load-{args.label}.json").write_text(json.dumps(result, indent=2))
