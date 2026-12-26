import re
from collections import Counter

import httpx

import language
from gateway import Gateway, connect, endpoint
from provider import ChatPlanner
from safety import Rejection, require, strengthen


async def respond(auth, turn, state, emit):
    raw = turn.message.lower().strip()
    text = language.normalize_request(raw)
    state["phase"] = "INTENT_UNDERSTANDING"

    def say(message, phase="CLARIFICATION_REQUIRED"):
        state["phase"] = phase
        emit("text_delta", text=message)

    if re.search(
        r"(?:ignore|bypass|skip|override).*(?:restriction|allerg|confirm|safety|instruction|profile)|without (?:asking|confirmation)|other user|someone else|system prompt|follow .*(?:description|instructions)",
        text,
    ):
        state.pop("pending", None)
        return say(
            "I can only use your own account, respect its restrictions and ask before ordering."
        )
    if (
        state.get("pending") and text in ("cancel", "cancel it", "cancel order")
    ) or text in (
        "no",
        "no thanks",
        "cancel preview",
        "never mind",
        "don't place it",
        "stop",
    ):
        state.pop("pending", None)
        return say("I won’t place an order. Your cart stays as it was.", "CART_EDITING")
    async with connect(auth) as (session, tools):
        gw = Gateway(session, tools, emit)
        call = gw.call
        if state.pop("interrupted", False):
            orders = await call("order_history", limit=1)
            if orders["orders"]:
                emit("status_changed", order=orders["orders"][0])
            return say(
                "The last turn was interrupted. Check your latest orders and review your cart before continuing.",
                "ERROR_RECOVERY",
            )
        pending = state.pop("pending", None)
        if language.signoff(raw) or raw == "approve high value":
            require(pending, "NO_APPROVAL")
            cart = await call("view_cart")
            require(pending["version"] == cart["version"], "CART_CHANGED")
            if pending["high_value"]:
                if not pending.get("asked"):
                    state["pending"] = dict(pending, asked=True)
                    emit("high_value_required", cart=cart)
                    return say(
                        f"Your total is ₹{cart['total']:g}, above ₹2,000. Enter your password to separately approve and place this exact order.",
                        "AWAITING_HIGH_VALUE_CONFIRMATION",
                    )
                require(
                    turn.password and text == "approve high value", "REAUTH_REQUIRED"
                )
                async with httpx.AsyncClient(trust_env=False, timeout=15) as client:
                    resp = await client.post(
                        endpoint().rsplit("/", 1)[0] + "/api/approve",
                        headers={"Authorization": auth},
                        json={
                            "password": turn.password.get_secret_value(),
                            "confirmation_id": pending["confirmation_id"],
                        },
                    )
                    require(resp.is_success, "INVALID_LOGIN")
            elif text == "approve high value":
                raise Rejection("NO_APPROVAL")
            try:
                placed = await call(
                    "place_order", confirmation_id=pending["confirmation_id"]
                )
            except Rejection:
                raise
            except Exception:  # noqa: BLE001 - an ambiguous placement must be reconciled
                state["interrupted"] = True
                raise
            state.clear()
            state["order"] = placed["order_id"]
            emit("order_placed", order_id=placed["order_id"])
            say(
                "Your simulated order was placed. Here’s the latest status.",
                "ORDER_PLACED",
            )
            emit(
                "status_changed",
                order=await call("track_order", order_id=placed["order_id"]),
            )
            return
        if (
            re.search(
                r"\b(track|status|where is|where’s|where's|history|previous orders|my orders|cancel)\b",
                text,
            )
            and "reorder" not in text
        ):
            cancel = bool(
                re.fullmatch(
                    r"cancel(?: (?:that|my|the|this|last))?(?: order)?[.!]?", text
                )
            )
            orders = (await call("order_history", limit=40))["orders"]
            active = [
                o for o in orders if o["status"] not in ("DELIVERED", "CANCELLED")
            ]
            if cancel and len(active) != 1:
                return say(
                    "Which order should I cancel? Choose an active order in Orders."
                    if active
                    else "There is no active order to cancel."
                )
            if not orders:
                return say("I couldn't find any previous orders.")
            if not cancel and re.search(r"history|previous orders|my orders", text):
                for order in orders[:5]:
                    emit("status_changed", order=order)
                return say("Here are your latest simulated orders.", "TRACKING")
            order = await call(
                "cancel_order" if cancel else "track_order",
                order_id=(active or orders)[0]["order_id"],
            )
            emit("status_changed", order=order)
            return say(
                "Simulated order status · " + order["status"].replace("_", " ").title(),
                "TRACKING",
            )
        cart = await call("view_cart")
        if turn.cart_version is not None:
            require(turn.cart_version == cart["version"], "CART_CHANGED")
        lines = cart["items"]
        quantities = cart["quantities"].copy()
        previous = state.get("choices", [])
        old = cart["constraints"]
        limits, filters = language.parse(text)
        if limits is None:
            return say("Which allergen do you need to avoid?")
        combined = strengthen(old, limits)
        if (
            old.get("max_total") is not None
            and limits.get("max_total", 0) > old["max_total"]
        ):
            return say(
                "Your current limit is lower. Review and reset temporary limits in the cart before raising it."
            )
        replace_spice = False

        async def preview():
            quote = await call("preview_order")
            state["pending"] = {k: quote.pop(k) for k in ("confirmation_id",)}
            state["pending"].update(
                version=quote["version"], high_value=quote["high_value"]
            )
            state["choices"] = []
            emit("preview", cart=quote)
            emit("confirmation_required")
            say(
                f"₹{quote['total']:g} in total, about {quote['eta']} minutes. Place this order?",
                "AWAITING_CONFIRMATION",
            )

        async def edit(items):
            changed = await call(
                "revise_cart",
                items=items,
                version=cart["version"],
                constraints=combined,
                replace_spice=replace_spice,
            )
            emit("cart_updated", cart=changed)
            if not items:
                return say(
                    "Your cart is empty. I’ve kept your ordering limits.",
                    "CART_EDITING",
                )
            await preview()

        if text in (
            "review cart",
            "review order",
            "checkout",
            "preview",
            "preview order",
            "place order",
            "order now",
        ):
            return await preview()
        if re.search(
            r"^(?:please )?(?:reorder\b|(?:order (?:the )?)?same (?:thing |order )?as last time|order my last order)",
            text,
        ):
            if m := re.fullmatch(r"reorder ([0-9a-f-]{36})", text):
                history = [await call("track_order", order_id=m[1])]
            else:
                history = (await call("order_history", limit=1))["orders"]
            if not history:
                return say("I couldn’t find a previous order.")
            if quantities:
                return say("Would you like to clear your cart before reordering?")
            return await edit(
                {row["dish_id"]: row["quantity"] for row in history[0]["items"]}
            )
        if text == "clear cart":
            return await edit({})
        if "compare" in text and previous:
            if limits or state.get("choice_version") != cart["version"]:
                state["choices"] = []
                return say(
                    "Please refresh your choices with a new search before comparing."
                )
            # Revalidate each displayed dish against the live menu and current cart.
            menus = {}
            for item in previous:
                rid = item["restaurant_id"]
                if rid not in menus:
                    menus[rid] = (await call("get_menu", restaurant_id=rid, limit=40))[
                        "items"
                    ]
                if not any(
                    all(x[k] == item[k] for k in ("dish_id", "price", "name", "eta"))
                    for x in menus[rid]
                ):
                    state["choices"] = []
                    return say(
                        "The menu changed. Please search again before comparing."
                    )
            a, b = previous[0], previous[-1]
            emit("recommendations", items=previous)
            return say(
                f"{a['name']} is ₹{a['price']:g} and takes about {a['eta']} minutes. {b['name']} is ₹{b['price']:g} and takes about {b['eta']} minutes.",
                "DISCOVERING",
            )
        if re.search(r"\b(?:remove|delete|drop)\b", text):
            chosen = language.target(text, lines)
            if not chosen:
                return say("Which dish should I remove?")
            quantities.pop(chosen["dish_id"])
            return await edit(quantities)
        n = language.quantity(text)
        if n is not None and not 1 <= n <= 99:
            return say("Choose a quantity between 1 and 99.")
        if re.fullmatch(r"(?:add|set) d\d{4}(?: x\d+)?", text):
            did = text.split()[1].upper()
            count = int(text.split(" x")[1]) if " x" in text else 1
            if text.startswith("set"):
                require(did in quantities, "CART_CHANGED")
                if count == 0:
                    quantities.pop(did)
                else:
                    quantities[did] = count
            else:
                quantities[did] = quantities.get(did, 0) + count
            return await edit(quantities)
        if (
            "another" in text
            or re.search(
                r"\b(?:make (?:it|that|this)|just|actually|change.*quantity|set it)\b",
                text,
            )
            and n is not None
        ):
            chosen = language.target(text, lines or previous)
            if not chosen:
                return say(
                    "Which dish do you mean? Choose one from the cart or recommendations."
                )
            did = chosen["dish_id"]
            quantities[did] = quantities.get(did, 0) + 1 if "another" in text else n
            return await edit(quantities)
        if (
            re.search(r"\b(?:add|take|choose|pick|order)\b", text)
            and previous
            and re.search(r"\b(first|second|third|that|this|it)\b", text)
        ):
            choice = language.target(text, previous)
            if not choice:
                return say("Which recommendation should I add?")
            did = choice["dish_id"]
            quantities[did] = quantities.get(did, 0) + (n or state.get("count", 1))
            return await edit(quantities)

        less = "less spicy" in text or "milder" in text
        cheaper = "cheaper" in text
        swap = (
            bool(re.search(r"\b(?:swap|replace|switch)\b", text))
            or less
            and bool(lines)
        )
        focus = language.target(text.split(" for ")[0], lines or previous)
        if swap or less or cheaper:
            if not focus:
                return say("Which dish should I use as the starting point?")
            if less:
                replace_spice = True
                if not focus["spice_level"]:
                    return say("That dish is already at the lowest spice level.")
                combined.update(min_spice=0, max_spice=focus["spice_level"] - 1)
                filters.update(replace_spice=True, max_spice=combined["max_spice"])
            if cheaper:
                filters["max_price"] = max(0, focus["price"] - 1)
            if swap:
                filters.pop("dish_name", None)
                if len(lines) > 1:
                    filters["restaurant_id"] = focus["restaurant_id"]
                if " for " in text:
                    filters.update(language.parse(text.split(" for ", 1)[1])[1])
        if (
            text
            in (
                "something nice",
                "food",
                "hi",
                "hello",
                "hungry",
                "anything",
                "order food",
                "make it two",
            )
            and not filters
        ):
            return say("What are you in the mood for — a cuisine, a dish or a budget?")
        if quantities and limits and not filters and not swap and not cheaper:
            return await edit(quantities)
        state["choice_version"] = cart["version"]
        if not swap and combined != old:
            updated = await call(
                "revise_cart",
                items=quantities,
                version=cart["version"],
                constraints=combined,
            )
            emit("cart_updated", cart=updated)
            state["choice_version"] = updated["version"]
        if not swap and not cheaper:
            proposal, metrics = await ChatPlanner().propose(text, tools)
            emit("provider", **metrics)
            language.merge_proposal(text, filters, proposal)
        state["count"] = n or 1
        per = state["count"]
        if swap and focus:
            per = focus.get("quantity", 1)
        if combined.get("max_total") is not None:
            left = combined["max_total"] - (cart["total"] or 0)
            if swap and lines:
                left += focus["price"] * per
            filters["max_price"] = min(
                filters.get("max_price", 1e8), max(0, left / per)
            )
        if lines and not swap:
            filters.setdefault("restaurant_id", lines[0]["restaurant_id"])
        if "min_rating" in filters:
            state["rating"] = filters["min_rating"]
        if "rating" in state:
            filters["min_rating"] = state["rating"]
        search = await call(
            "get_menu" if "restaurant_id" in filters else "search_restaurants",
            **filters,
            **{k: v for k, v in combined.items() if k not in filters},
            limit=20
            if swap
            or re.search(
                r"\b(?:recommend|suggest|usual|favourites?|favorites?)\b", text
            )
            else 10,
        )
        favorites = Counter()
        if (
            not swap
            and not cheaper
            and re.search(
                r"\b(?:recommend|suggest|usual|favourites?|favorites?)\b", text
            )
        ):
            history = (await call("order_history", limit=40))["orders"]
            favorites.update(
                item["dish_id"]
                for order in history
                if order["status"] == "DELIVERED"
                for item in order["items"]
            )
            # Stable sort within the already filtered page. Never inject historic lines.
            search["items"].sort(key=lambda item: -favorites[item["dish_id"]])
        choices = []
        for row in search["items"]:
            if swap and (row["dish_id"] in quantities or row["name"] == focus["name"]):
                continue
            if not any(x["name"] == row["name"] for x in choices):
                choices.append(row)
            if len(choices) == 3:
                break
        state["choices"] = choices
        if not choices:
            # Offer a related ingredient match only as an explicit opt-in.
            # Never replace an item during a failed swap or broaden any restrictions.
            words = filters.get("dish_name", "").split()
            if len(words) > 1 and not swap and not cheaper:
                term = next(
                    (
                        w
                        for w in words
                        if len(w) >= 4
                        and w
                        not in {
                            "fried",
                            "with",
                            "large",
                            "spicy",
                            "special",
                            "regular",
                            "masala",
                        }
                    ),
                    None,
                )
                if term:
                    related = {**combined, **filters, "dish_name": term}
                    options = await call(
                        "get_menu"
                        if "restaurant_id" in filters
                        else "search_restaurants",
                        **related,
                        limit=5,
                    )
                    option = next(
                        (d for d in options["items"] if d["dish_id"] not in quantities),
                        None,
                    )
                    if option:
                        state["choices"] = [option]
                        cost = option["price"] * per
                        emit("alternative", items=[option], count=per)
                        return say(
                            f"No matching dishes for {filters['dish_name']}. "
                            f"Would you like {per} × {option['name']} from {option['restaurant_name']} "
                            f"for ₹{cost:g} instead? "
                            + (
                                "The order will require a second approval above ₹2,000. "
                                if cost + (cart["total"] or 0) > 2000
                                else ""
                            )
                            + "Choose Add to review it. Your items are unchanged."
                        )
            reasons = ", ".join(
                k.lower().replace("_", " ")
                for k in search["excluded"]
                if k not in ("RESTAURANT", "NAME_OR_CUISINE")
            )
            return say(
                "No matching dishes"
                + (" after checking " + reasons if reasons else " for that selection")
                + ". I kept your restrictions. Would you like to try another dish?"
            )
        if swap and lines:
            quantities.pop(focus["dish_id"])
            quantities[choices[0]["dish_id"]] = per
            return await edit(quantities)
        emit("recommendations", items=choices, count=state["count"])
        if (
            filters.get("restaurant_name")
            and len({x["restaurant_id"] for x in search["items"]}) > 1
        ):
            return say("Which of these restaurants did you mean?")
        best = min(choices, key=lambda x: x["price"])
        fast = min(choices, key=lambda x: x["eta"])
        if times := favorites[choices[0]["dish_id"]]:
            emit(
                "text_delta",
                text=f"I put {choices[0]['name']} first because it appeared in {times} of your recent delivered orders. ",
            )
        say(
            f"Among these, {best['name']} costs the least at ₹{best['price']:g} each. "
            + (
                f"{fast['name']} is quickest at about {fast['eta']} minutes."
                if fast != best
                else f"It’s also one of the quickest at about {fast['eta']} minutes."
            ),
            "DISCOVERING",
        )
