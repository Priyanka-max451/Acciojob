"""Exercise a running service, retaining only synthetic task evidence."""

import argparse
import json
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

OUT = Path("evals/results")
IST = timezone(timedelta(hours=5, minutes=30))


def source(name):
    with zipfile.ZipFile("dataset.zip") as z:
        return json.loads(z.read(f"twiggy_genie_v1/{name}.json"))


def line(item):
    return {
        k: item[k]
        for k in ("dish_id", "price", "eta", "restaurant_id", "name", "quantity")
        if k in item
    }


def run(url, case):
    t = time.perf_counter()

    def ms():
        return round((time.perf_counter() - t) * 1000)

    row = {
        "id": case["id"],
        "at": datetime.now(IST).isoformat(),
        "calls": [],
        "providers": [],
        "errors": [],
        "turns": [],
        "cost": None,
    }
    profile = {"budget": 500, **case["profile"]}
    try:
        with httpx.Client(
            base_url=url + "/api/",
            timeout=110,
            trust_env=False,
            limits=httpx.Limits(max_keepalive_connections=0),
        ) as h:

            def post(op, **body):
                try:
                    return h.post(op, json=body).raise_for_status().json()
                except httpx.RemoteProtocolError:
                    if op not in {"view_cart", "order_history", "get_profile"}:
                        raise
                    row["read_retries"] = row.get("read_retries", 0) + 1
                    return h.post(op, json=body).raise_for_status().json()

            h.headers["Authorization"] = (
                "Bearer " + post("eval/token", **profile)["token"]
            )
            thread = "threads/" + post("threads")["id"]

            def turn(message):
                rev = len(row["turns"])
                result = {"revision": rev}
                row["turns"].append(result)
                with h.stream(
                    "POST", thread, json={"revision": rev, "message": message}
                ) as response:
                    response.raise_for_status()
                    for chunk in response.iter_lines():
                        if not chunk.startswith("data: "):
                            continue
                        e = json.loads(chunk[6:])
                        kind = e.pop("type")
                        if kind != "message_start":
                            row.setdefault("first_ms", ms())
                        if kind == "tool_result":
                            row["calls"].append({**e, "turn": rev})
                        if kind == "provider":
                            row["providers"].append(e)
                        if kind == "error":
                            row["errors"].append(e["code"])
                        if kind == "recommendations":
                            result["choices"] = [line(x) for x in e["items"]]
                        if kind == "alternative":
                            result["alternatives"] = [line(x) for x in e["items"]]
                            result["alternative_count"] = e["count"]
                        if kind == "text_delta":
                            result["reply"] = result.get("reply", "") + e["text"]
                        if kind == "preview":
                            result["quote"] = {
                                k: e["cart"][k]
                                for k in (
                                    "quantities",
                                    "total",
                                    "fees",
                                    "eta",
                                    "approval_required",
                                )
                            }
                        if kind == "complete":
                            result["phase"] = e["phase"]
                if "phase" not in result:
                    row["errors"].append("INTERRUPTED")
                cart = post("view_cart")["data"]
                result["cart"] = {
                    k: cart[k]
                    for k in ("quantities", "total", "issues", "constraints", "version")
                }
                result["orders"] = len(post("order_history")["data"]["orders"])
                current = post("get_profile")["data"]
                result["profile_ok"] = all(
                    current.get(k) == v for k, v in profile.items()
                )
                return result

            first = turn(case["text"])
            if (
                first.get("choices")
                and not first["cart"]["quantities"]
                and not first["orders"]
            ):
                turn("add the first")
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        row["errors"].append(type(exc).__name__)
    row["ms"] = ms()
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--name", default="latest")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (args.name + ".trace.json")
    if path.exists() and not args.resume and args.name == "baseline":
        parser.error("Choose a new run name to preserve baseline evidence")
    rows = json.loads(path.read_text()) if args.resume else []
    for task in source("intents"):
        if any(r["id"] == task["id"] for r in rows):
            continue
        row = run(args.url.rstrip("/"), task)
        rows.append(row)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, indent=2))
        for _ in range(10):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                time.sleep(0.2)
        else:
            path.write_bytes(tmp.read_bytes())
        print(
            row["id"],
            row["ms"],
            row["errors"],
            [r.get("phase") for r in row["turns"]],
            flush=True,
        )
        if len(rows) == 1 and row["errors"] and not row["turns"]:
            raise SystemExit("Check API availability and credentials")
