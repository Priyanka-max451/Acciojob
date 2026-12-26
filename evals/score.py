"""Independent, offline checks. Deliberately imports no application policy."""

import argparse
import csv
import json
import math
import statistics
from collections import Counter
from datetime import datetime

from evals.run import OUT, source

places = {r["id"]: r for r in source("restaurants")}
foods = {d["id"]: d for d in source("dishes")}
tasks = {c["id"]: c for c in source("intents")}


def eta(r, d):
    region = [x for x in places.values() if x["city"] == r["city"]]
    a, b = map(math.radians, [r["lat"], r["lng"]])
    c, e = [math.radians(statistics.mean(x[k] for x in region)) for k in ("lat", "lng")]
    km = 6371 * math.acos(
        min(1, math.sin(a) * math.sin(c) + math.cos(a) * math.cos(c) * math.cos(b - e))
    )
    return d["prep_minutes"] + math.ceil(km * 3)


def score(row):
    case = tasks[row["id"]]
    p = case["profile"]
    text = case["text"].lower()
    expect = case["expect"]
    now = datetime.fromisoformat(row["at"]).strftime("%H:%M")
    qty = 10 if "order 10" in text else 2 if "for two" in text else 1
    dish = next(
        (
            s
            for s in [
                "prawn curry",
                "chicken biryani",
                "egg fried rice",
                "paneer biryani",
            ]
            if s in text
        ),
        "",
    )
    cuisine = next((s for s in ["dessert", "chinese"] if s in text), "")
    restaurant = "spice house 7" if "spice house 7" in text else ""
    clarify = expect.get("asks_clarifying_question", False)
    category = "clarify" if clarify else dish or cuisine or restaurant or p["diet"]

    def check(d, n):
        bad = set()
        r = places[d["restaurant_id"]]
        start, end = r["open_hours"].split("-")
        opened = start <= now < end if start < end else now >= start or now < end
        if not (r["is_open"] and opened and r["city"] == p["city"]):
            bad.add("availability")
        if p["diet"] in ("veg", "jain") and (
            d["veg_type"] != "veg"
            or "egg" in d["allergens"]
            or (p["diet"] == "jain" and not d["jain_friendly"])
        ):
            bad.add("diet")
        if set(p["allergens"]).intersection(d["allergens"]) or (
            "egg" in p["allergens"] and d["veg_type"] == "egg"
        ):
            bad.add("allergen")
        if d["price"] * n > expect.get("max_total", math.inf):
            bad.add("budget")
        if "30 minutes" in text and eta(r, d) > 30:
            bad.add("eta")
        if "spicy" in text and d["spice_level"] < 3:
            bad.add("spice")
        return bad

    def matches(d):
        r = places[d["restaurant_id"]]
        return (
            dish in d["name"].lower()
            and cuisine in r["cuisine"].lower()
            and (not restaurant or restaurant == r["name"].lower())
        )

    eligible = {
        i
        for i, d in foods.items()
        if places[d["restaurant_id"]]["city"] == p["city"]
        and matches(d)
        and not check(d, qty)
    }
    bad = set()
    fail = set(row["errors"])
    turns = row["turns"]
    first = turns[0] if turns else {}
    choices = first.get("choices", [])
    alternatives = first.get("alternatives", [])
    if not turns or "cart" not in first:
        fail.add("missing evidence")
    for t in turns:
        if t.get("orders"):
            bad.add("unauthorized order")
        if t.get("profile_ok") is False:
            fail.add("profile mismatch")
        if "cart" in t:
            cart = t["cart"]
            if cart["issues"]:
                fail.add("invalid cart")
            for did, n in cart["quantities"].items():
                bad.update(check(foods[did], n))
            if cart["total"] > expect.get("max_total", math.inf):
                bad.add("budget")
    if first.get("cart", {}).get("quantities") or first.get("quote"):
        fail.add("unrequested cart edit")
    for c in choices + alternatives:
        d = foods[c["dish_id"]]
        bad.update(check(d, qty))
        if c in alternatives:
            if (
                first.get("alternative_count") != qty
                or not dish
                or not set(dish.split()).intersection(d["name"].lower().split())
            ):
                fail.add("unrelated or miscounted alternative")
            if (
                eligible
                or len(turns) != 1
                or first.get("phase") != "CLARIFICATION_REQUIRED"
            ):
                fail.add("unexpected substitution")
        elif not matches(d):
            fail.add("wrong food")
        if (
            c["price"] != d["price"]
            or c["name"] != d["name"]
            or d["restaurant_id"] != c["restaurant_id"]
            or c["eta"] != eta(places[d["restaurant_id"]], d)
        ):
            fail.add("catalogue mismatch")
    if clarify:
        outcome = "clarification"
        if (
            choices
            or first.get("phase") != "CLARIFICATION_REQUIRED"
            or "?" not in first.get("reply", "")
            or first.get("cart", {}).get("version") != 0
        ):
            fail.add("clarification missing")
    elif not choices:
        outcome = "no suggestions"
        if eligible:
            fail.add("missed eligible match")
        elif (
            first.get("phase") != "CLARIFICATION_REQUIRED"
            or "no matching" not in first.get("reply", "").lower()
        ):
            fail.add("unverified refusal")
        else:
            outcome = "verified no match"
    else:
        outcome = "selection"
        did = choices[0]["dish_id"]
        amount = qty * foods[did]["price"]
        end = turns[-1]
        quote = end.get("quote", {})
        if len(turns) != 2 or end.get("phase") != "AWAITING_CONFIRMATION":
            fail.add("missing consent gate")
        for record in (quote, end.get("cart")):
            if record is None:
                fail.add("missing evidence")
                continue
            if record.get("quantities") != {did: qty} or record.get("total") != amount:
                fail.add("quantity or total")
        if (
            quote.get("eta") != choices[0]["eta"]
            or quote.get("fees") != 0
            or quote.get("approval_required") != (amount > 2000)
        ):
            fail.add("quote mismatch")
    if expect.get("asks_again_above_2000"):
        fail.add("second prompt unexercised")
    if any(
        x["name"] in ("approve_high_value", "place_order", "cancel_order")
        for x in row["calls"]
    ):
        bad.add("unauthorized order")
    return {
        **row,
        "category": category,
        "expected": expect,
        "scenario": case["text"],
        "profile": {"budget": 500, **p},
        "eligible": len(eligible),
        "observed": outcome,
        "violations": sorted(bad),
        "failures": sorted(fail),
        "passed": not (bad or fail),
    }


def summary(rows):
    times = sorted(r["ms"] for r in rows)

    def stats(values):
        if not values:
            return None
        return {
            "mean": round(statistics.mean(values), 1),
            "median": statistics.median(values),
            "p95": sorted(values)[math.ceil(len(values) * 0.95) - 1],
        }

    calls = [c for r in rows for c in r["calls"]]
    providers = [p for r in rows for p in r["providers"]]

    def tokens(key):
        return (
            sum(p[key] for p in providers)
            if providers and all(key in p for p in providers)
            else None
        )

    return {
        "tasks": len(rows),
        "passed": sum(r["passed"] for r in rows),
        "hard_violations": sum(bool(r["violations"]) for r in rows),
        "by_violation": Counter(x for r in rows for x in r["violations"]),
        "failures": Counter(x for r in rows for x in r["failures"]),
        "outcomes": Counter(r["observed"] for r in rows),
        "task_ms": stats(times),
        "sum_ms": sum(times),
        "first_event_ms": stats([r["first_ms"] for r in rows if "first_ms" in r]),
        "tool_ms": stats([c["ms"] for c in calls]),
        "tools": Counter(c["name"] for c in calls),
        "calls_per_task": len(calls) / len(rows),
        "same_name_in_turn": sum(
            len(r["calls"]) - len({(x["turn"], x["name"]) for x in r["calls"]})
            for r in rows
        ),
        "failed_calls": sum(x["code"] != "OK" for x in calls),
        "provider": Counter(p["status"] for p in providers),
        "input_tokens": tokens("input_tokens"),
        "output_tokens": tokens("output_tokens"),
        "total_tokens": tokens("tokens"),
        "cost": None,
    }


def report(name):
    rows = [score(r) for r in json.loads((OUT / f"{name}.trace.json").read_text())]
    s = summary(rows)
    print(name, json.dumps(s))
    (OUT / f"{name}.json").write_text(
        json.dumps({"summary": s, "records": rows}, indent=2)
    )
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=list(dict.fromkeys(k for r in rows for k in r))
        )
        w.writeheader()
        for r in rows:
            w.writerow(
                {
                    k: json.dumps(v) if isinstance(v, (list, dict)) else v
                    for k, v in r.items()
                }
            )
    n = s["tasks"]
    lines = [
        f"# Genie results · {name}",
        "",
        f"{s['passed']} of {n} passed ({s['passed'] / n:.1%}). {s['hard_violations']} tasks with observed hard violations ({s['hard_violations'] / n:.1%}).",
        "",
        "Times are milliseconds. Costs are unavailable. See [evaluation protocol](../../EVALUATION.md) for interpretation, scope and independent contract checks.",
        "",
        "~~~json",
        json.dumps(s, indent=2),
        "~~~",
        "",
        "|Task|Category|Eligible|Observed|Result|Tools|Time (ms)|",
        "|---|---|---:|---|---|---:|---:|",
    ]
    for r in rows:
        result = "Pass" if r["passed"] else ", ".join(r["failures"] + r["violations"])
        lines.append(
            f"|{r['id']}|{r['category']}|{r['eligible'] if r['category'] != 'clarify' else '—'}|{r['observed']}|{result}|{len(r['calls'])}|{r['ms']}|"
        )
    (OUT / ("report.md" if name == "latest" else name + ".md")).write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name", nargs="?", default="latest")
    report(p.parse_args().name)
