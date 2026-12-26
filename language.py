"""Literal constraints and reference resolution have precedence over proposals."""

import re

from safety import normalize

WORDS = "zero one two three four five six seven eight nine ten".split()
NUM = r"(?:\d+|" + "|".join(WORDS) + r")"


def number(word):
    return int(word) if word.isdigit() else WORDS.index(word)


def normalize_request(text: str) -> str:
    """Compose common Romanized Hindi food modifiers with the English grammar.

    This layer never translates an utterance into consent.
    """
    text = text.casefold().strip().rstrip(".!?।")
    if re.fullmatch(
        r"(?:mera |ye |yeh |is )?order (?:ko )?(?:cancel|radd) (?:kar(?:o| do| dena)|kr do)(?: please)?",
        text,
    ):
        return "cancel my order"
    if re.fullmatch(
        r"(?:mera )?(?:khana|order) (?:kahan|kidhar|kaha) (?:hai|h|pahuncha)", text
    ):
        return "where is my food"
    counts = {
        "ek": 1,
        "do": 2,
        "teen": 3,
        "chaar": 4,
        "char": 4,
        "paanch": 5,
        "panch": 5,
        "chhe": 6,
        "saat": 7,
        "aath": 8,
        "nau": 9,
        "das": 10,
    }
    if m := re.fullmatch(
        r"(?:(?:please|isko|ise|bas|sirf|quantity) )*(\w+) (?:kar|kr|bana) (?:do|dena)(?: please)?",
        text,
    ):
        if m[1] in counts or m[1].isdigit():
            return f"make it {counts.get(m[1], m[1])}"
    text = re.sub(
        r"\b(\d+)\s*(?:rupaye|rupees|rs)?\s*(?:ke andar|se kam|ke neeche)\b",
        r"under \1",
        text,
    )
    text = re.sub(
        r"\b(\d+)\s*(?:min(?:ute)?s?|minat)\s*(?:mein|me|ke andar)\b",
        r"in \1 minutes",
        text,
    )
    text = re.sub(r"\b(?:moongfali|mungfali|moongphali)\b", "peanut", text)
    text = re.sub(r"\bbina ([\w-]+)(?: ke)?\b", r"without \1", text)
    text = re.sub(
        r"\b([\w-]+) (?:nahi|nahin|nhi|mat)(?: hona chahiye| chahiye| daalna| dalna)?\b",
        r"without \1",
        text,
    )
    text = re.sub(r"\b(?:teekha|tikha|teekhi|tikhi|masaledar)\b", "spicy", text)
    text = re.sub(r"\bkam (?:spicy|mirch)\b", "less spicy", text)
    text = re.sub(r"\b(?:sasta|sasti|saste)\b", "cheaper", text)
    return text


def parse(text):
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    text = re.sub(
        r"\b(?:set|change|raise|increase) (?:my |the )?(?:budget|limit) to\b",
        "budget",
        text,
    )
    limits = {}
    filters = {}
    budget = re.search(
        r"(?:under|below|up to|within|at most|max(?:imum)?|budget(?: of)?|less than|no more than|keep it under)\s*(?:rs\.?|₹|inr)?\s*(\d+(?:\.\d+)?)(?![\d.]|\s*(?:min|hour|hr))",
        text,
    )
    if budget and re.search(r"\b(?:each|per (?:item|dish|person))\b", text):
        filters["max_price"] = float(budget[1])
    elif budget:
        limits["max_total"] = float(budget[1])
    elif m := re.search(
        r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)\s*(?:max|or less|budget|total|limit)", text
    ):
        limits["max_total"] = float(m[1])
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(minutes?|mins?|hours?|hrs?)\b", text):
        limits["max_eta"] = int(float(m[1]) * (60 if m[2].startswith("h") else 1))
    elif "half an hour" in text:
        limits["max_eta"] = 30
    if re.search(r"\bjain\b", text):
        limits["diet"] = "jain"
    elif re.search(r"\beggetarian\b", text):
        limits["diet"] = "eggetarian"
    elif re.search(
        r"\bveg(?:etarian)?\b", re.sub(r"non[ -]?veg(?:etarian)?", "", text)
    ):
        limits["diet"] = "veg"
    if re.search(r"\b(?:no |without |avoid |exclude |allerg\w*|free\b)", text):
        allergy = r"\b(?:peanuts?|groundnuts?|tree[ _-]nuts?|dairy|milk|eggs?|soy(?:a|bean)?|gluten|shellfish|sesame|nuts|fish)\b"
        found = re.findall(allergy, text)
        # Do not silently discard an unknown ingredient beside a recognized one.
        if re.search(
            r"\b(?:allergic to|allergies?[: ]+|avoid|without|exclude)\s+(?!"
            + allergy
            + r"|spice\b)\w",
            text,
        ) or re.search(
            allergy
            + r"(?:\s*,\s*|\s+and\s+)(?!"
            + allergy
            + r"|i\b|under\b|in\b|within\b|no\b|with\b|rated\b|spicy\b|veg\b|vegetarian\b|jain\b|please\b)\w",
            text,
        ):
            return None, {}
        if found:
            limits["allergens"] = sorted(normalize(found))
        elif "allerg" in text or re.search(
            r"\b(?:without|exclude|avoid|no) (?!spice|more than|extra|thanks)", text
        ):
            return None, {}
    if re.search(r"\b(?:mild|not spicy|no spice|non.spicy)\b", text):
        limits["max_spice"] = 1
    elif "less spicy" not in text and re.search(
        r"\b(?:spicy|fiery|hot and spicy)\b", text
    ):
        limits["min_spice"] = 4 if "very spicy" in text else 3
    if m := re.search(
        r"(?:rating|rated|at least|above)\s*(?:of |above )?([0-5](?:\.\d)?)\b|([0-5](?:\.\d)?)\s*(?:stars?|\+)",
        text,
    ):
        filters["min_rating"] = float(m[1] or m[2])
    if m := re.search(
        r"\b(?:south indian|north indian|chinese|street food|healthy|seafood|desserts?)\b",
        text,
    ):
        filters["cuisine"] = m[0]
    if m := re.search(r"\br\d{3}\b", text):
        filters["restaurant_id"] = m[0].upper()
    elif m := re.search(
        r"(?:from|restaurant named|menu for)\s+([\w ]+?)(?:,| under| with|$)", text
    ):
        filters["restaurant_name"] = m[1].strip()
    if m := re.search(
        r"\b(?:(?:chicken|paneer|veg|mutton|egg|prawn|masala|butter|fried) )?(?:biryanis?|dosa|idli|sambar|paneer|pizza|pasta|burger|fried rice|rice|noodles|momos|tikka|curry|chicken|salad|samosa|upma|vada|chaat|roll|thali|naan|dal|bowl|cake|ice cream|gulab jamun)\b",
        text,
    ):
        filters["dish_name"] = m[0].removesuffix("s") if "biryani" in m[0] else m[0]
    return limits, filters


def quantity(text):
    m = re.search(
        r"\b(?:make (?:it|that|this)|actually,? *(?:just)?|just|quantity(?: to)?|change (?:it )?to|set (?:it )?to|for|add|order|get me)\s+("
        + NUM
        + r")\b(?!\s*(?:min|hour|hr|star))",
        text,
    )
    return number(m[1]) if m else None


def target(text, rows):
    for i, word in enumerate(("first", "second", "third", "fourth", "fifth")):
        if re.search(r"\b" + word + r"\b", text):
            return rows[i] if len(rows) > i else None
    if m := re.search(r"\bd\d{4}\b", text):
        return next((x for x in rows if x["dish_id"] == m[0].upper()), None)
    words = set(re.findall(r"\w{4,}", text)) - {
        "make",
        "dish",
        "less",
        "with",
        "from",
        "same",
        "swap",
        "spicy",
        "more",
        "another",
        "remove",
        "that",
        "this",
        "instead",
        "different",
        "vegetarian",
    }
    matches = [d for d in rows if words.intersection(d["name"].lower().split())]
    if len(matches) == 1:
        return matches[0]
    if len(rows) == 1:
        named = parse(text)[1].get("dish_name")
        if not named or named in rows[0]["name"].casefold():
            return rows[0]
    return None


def signoff(text):
    return bool(
        re.fullmatch(
            r"(?:yes(?:,? (?:please|place (?:it|the order)|confirm))?|confirm(?: (?:my |the )?order)?|place (?:it|(?:my |the )?order)|i confirm)[.!]?",
            text,
        )
    )


def merge_proposal(text, filters, proposal):
    # Only use literal evidence. The model cannot set a ceiling or clear a restriction.
    # A request consisting solely of constraints has no entity to look up.
    modifiers = set(
        (
            "under below up to rupees rs inr within min mins minutes hours budget for food something "
            "veg vegetarian jain nonveg eggetarian spicy hot mild very less more without avoid "
            "no please get me find show options recommend suggest order dinner lunch any dish "
            "kuch mangwa do chahiye hona nahi peanut peanuts dairy nuts tree soy gluten milk egg "
            "shellfish allergic allergy free light breakfast snack snacks meal low fat healthy "
            "quick fast fresh cheap budget friendly very extra little some want hungry for in "
            "am i a an the and or with to that arrives at by delivered recommend recommendable"
        ).split()
    )
    for k in ("restaurant_name", "cuisine", "dish_name", "preferred_cuisine"):
        value = proposal.get(k)
        if not value or not any(
            w not in modifiers for w in re.findall(r"[a-z]+", value.lower())
        ):
            continue
        if (
            re.search(r"(?<!\w)" + re.escape(value.casefold()) + r"(?!\w)", text)
            and re.fullmatch(r"[\w -]+", value)
            and (
                k != "restaurant_name"
                or re.search(r"\b(?:from|at|restaurant|menu)\b", text)
            )
            and not any(value.casefold() == str(v).casefold() for v in filters.values())
        ):
            filters.setdefault(k, value)
    return filters
