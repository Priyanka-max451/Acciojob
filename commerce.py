import json
import secrets
from decimal import Decimal

from fastapi.encoders import jsonable_encoder

import accounts
from accounts import digest
from catalogue import dishes, search
from database import transaction
from safety import Rejection, check_budget, require, safe, strengthen


def cart_items(q, u):
    return dict(q("SELECT did,qty FROM cart_items WHERE uid=:u", u=u).all())


def summary(q, u, profile, items, limits, version, strict=True):
    require(len(items) <= 40 and all(1 <= n <= 99 for n in items.values()), "QUANTITY")
    rows = list(dishes(q, u, profile, list(items))) if items else []
    total = Decimal(0)
    issues = []
    missing = sorted(items.keys() - {d["dish_id"] for d in rows})
    if missing:
        issues.append("UNKNOWN_DISH_OR_CITY")
    if len({d["restaurant_id"] for d in rows}) > 1:
        issues.append("MULTIPLE_RESTAURANTS")
    for d in rows:
        d["quantity"] = items[d["dish_id"]]
        total += d["price"] * d["quantity"]
        try:
            require(d["is_open"], "CLOSED")
            require(d["available"], "UNAVAILABLE")
            safe(d, profile, limits)
        except Rejection as e:
            issues.append(str(e))
    try:
        check_budget(total, limits)
    except Rejection as e:
        issues.append(str(e))
    if strict and issues:
        raise Rejection(issues[0])
    return jsonable_encoder(
        {
            "cart_id": u,
            "version": version,
            "items": rows,
            "quantities": items,
            "issues": issues,
            "total": None if missing else total,
            "currency": "INR",
            "fees": 0,
            "above_default": total > profile["budget"],
            "high_value": total > 2000,
            "eta": max((d["eta"] for d in rows), default=0),
            "constraints": limits,
            "warning": "Listed allergens only. Cross-contact cannot be ruled out.",
        }
    )


def save(q, u, items, limits):
    q("DELETE FROM cart_items WHERE uid=:u", u=u)
    for did, qty in items.items():
        q("INSERT INTO cart_items VALUES (:u,:d,:n)", u=u, d=did, n=qty)
    q(
        "UPDATE carts SET version=version+1,constraints=CAST(:c AS jsonb) WHERE uid=:u",
        u=u,
        c=json.dumps(limits),
    )


def checkout(q, u, p, op, b, items, cart, password):
    if op != "preview_order":
        key = digest(b.confirmation_id)
        ticket = q(
            """SELECT *,expires>clock_timestamp() live FROM confirmations
            WHERE digest=:k AND uid=:u FOR UPDATE""",
            k=key,
            u=u,
        ).first()
        require(ticket, "INVALID_CONFIRMATION")
        require(not ticket.used, "REPLAY")
        require(ticket.live, "EXPIRED")
        require(ticket.version == cart.version, "CART_CHANGED")
    require(items, "EMPTY_CART")
    snapshot = summary(q, u, p, items, cart.constraints, cart.version)
    if op == "preview_order":
        code = secrets.token_urlsafe(32)
        expires = q(
            """INSERT INTO confirmations(digest,uid,version,snapshot,expires)
            VALUES (:k,:u,:v,CAST(:s AS jsonb),clock_timestamp()+interval '5 minutes') RETURNING expires""",
            k=digest(code),
            u=u,
            v=cart.version,
            s=json.dumps(snapshot),
        ).scalar_one()
        return dict(
            snapshot,
            confirmation_id=code,
            expires=expires,
            approval_required=snapshot["high_value"],
        )
    require(ticket.snapshot == snapshot, "QUOTE_CHANGED")
    if op == "approve_high_value":
        require(snapshot["high_value"], "APPROVAL_UNNECESSARY")
        encoded = q("SELECT password_hash FROM users WHERE id=:u", u=u).scalar()
        if encoded:
            require(password, "REAUTH_REQUIRED")
            accounts.verify(encoded, password)
        require(not ticket.approved, "ALREADY_APPROVED")
        q("UPDATE confirmations SET approved=clock_timestamp() WHERE digest=:k", k=key)
        return {"approved": True}
    require(not snapshot["high_value"] or ticket.approved, "APPROVAL_REQUIRED")
    require(
        q(
            """UPDATE confirmations SET used=clock_timestamp()
        WHERE digest=:k AND used IS NULL AND expires>clock_timestamp()""",
            k=key,
        ).rowcount
        == 1,
        "EXPIRED",
    )
    order = q(
        """INSERT INTO orders(uid,digest,total,eta) VALUES (:u,:k,:t,:e)
        RETURNING id,created_at""",
        u=u,
        k=key,
        t=snapshot["total"],
        e=snapshot["eta"],
    ).one()
    for d in snapshot["items"]:
        q(
            "INSERT INTO order_items VALUES (:o,:dish_id,:name,:price,:quantity)",
            o=order.id,
            **d,
        )
    for state, minutes in [
        ("PLACED", 0),
        ("ACCEPTED", 1),
        ("PREPARING", 3),
        ("OUT_FOR_DELIVERY", max(4, snapshot["eta"] - 5)),
        ("DELIVERED", snapshot["eta"]),
    ]:
        q(
            "INSERT INTO order_events VALUES (:o,:s,:at+ :m * interval '1 minute')",
            o=order.id,
            s=state,
            at=order.created_at,
            m=minutes,
        )
    save(q, u, {}, {})
    return {"order_id": str(order.id), "status": "PLACED", "summary": snapshot}


def track(q, u, oid, cancel=False):
    order = (
        q(
            "SELECT id order_id,total,eta,created_at FROM orders WHERE id=:o AND uid=:u FOR UPDATE",
            o=oid,
            u=u,
        )
        .mappings()
        .first()
    )
    require(order, "ORDER_NOT_FOUND")
    now = q("SELECT clock_timestamp()").scalar()
    events = [
        dict(e)
        for e in q(
            "SELECT state,at FROM order_events WHERE oid=:o AND at<=:t ORDER BY at",
            o=oid,
            t=now,
        ).mappings()
    ]
    if cancel:
        require(events[-1]["state"] in ("PLACED", "ACCEPTED"), "TOO_LATE")
        q("DELETE FROM order_events WHERE oid=:o AND at>:t", o=oid, t=now)
        q("INSERT INTO order_events VALUES (:o,'CANCELLED',:t)", o=oid, t=now)
        events.append({"state": "CANCELLED", "at": now})
    items = [
        dict(x)
        for x in q(
            "SELECT did dish_id,name,price,qty quantity FROM order_items WHERE oid=:o ORDER BY did",
            o=oid,
        ).mappings()
    ]
    return dict(order, events=events, status=events[-1]["state"], items=items)


def history(q, u, page):
    # The caller holds the owner's cart lock, serializing placement and cancellation.
    rows = q(
        """SELECT id order_id,total,eta,created_at FROM orders WHERE uid=:u
             ORDER BY created_at DESC,id LIMIT :n OFFSET :off""",
        u=u,
        n=page.limit,
        off=page.offset,
    ).mappings()
    orders = {r["order_id"]: dict(r, events=[], items=[]) for r in rows}
    if orders:
        for oid, state, at in q(
            """SELECT oid,state,at FROM order_events
                WHERE oid=ANY(:ids) AND at<=statement_timestamp() ORDER BY at""",
            ids=list(orders),
        ):
            orders[oid]["events"].append({"state": state, "at": at})
            orders[oid]["status"] = state
        for oid, did, name, price, qty in q(
            """SELECT oid,did,name,price,qty FROM order_items
                WHERE oid=ANY(:ids) ORDER BY did""",
            ids=list(orders),
        ):
            orders[oid]["items"].append(
                {"dish_id": did, "name": name, "price": price, "quantity": qty}
            )
    return {"orders": list(orders.values())}


def execute(key, op, b, password=None):
    with transaction() as q:
        u = accounts.identity(q, key)
        cart = q(
            "SELECT version,constraints FROM carts WHERE uid=:u FOR UPDATE", u=u
        ).one()
        p = accounts.profile(q, u)
        q("INSERT INTO executions(uid,operation) VALUES (:u,:op)", u=u, op=op)
        if op == "get_profile":
            return p
        if op in ("search_restaurants", "get_menu"):
            return search(q, u, p, b, cart.constraints)
        if op in ("track_order", "cancel_order"):
            return track(q, u, b.order_id, op == "cancel_order")
        if op == "order_history":
            return history(q, u, b)
        items = cart_items(q, u)
        limits = cart.constraints
        if op == "view_cart":
            return summary(q, u, p, items, limits, cart.version, False)
        if op in ("preview_order", "place_order", "approve_high_value"):
            return checkout(q, u, p, op, b, items, cart, password)
        if op == "add_to_cart":
            items[b.dish_id] = items.get(b.dish_id, 0) + b.quantity
            if b.constraints:
                limits = strengthen(limits, b.constraints.model_dump())
        elif op in ("update_cart", "revise_cart"):
            require(b.version == cart.version, "CART_CHANGED")
            items = b.items
            if op == "revise_cart":
                if b.replace_spice:
                    limits = {
                        k: v
                        for k, v in limits.items()
                        if k not in ("min_spice", "max_spice")
                    }
                limits = strengthen(
                    limits, b.constraints.model_dump(exclude_defaults=True)
                )
        elif op == "restrict_cart":
            limits = strengthen(limits, b.model_dump())
        elif op == "constraints":
            limits = b.model_dump(exclude_defaults=True)
        else:
            raise Rejection("UNKNOWN_TOOL")
        result = summary(q, u, p, items, limits, cart.version + 1)
        save(q, u, items, limits)
        return result
