import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from database import transaction
from safety import Rejection, normalize, require

hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_hex(32))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def bearer(header):
    kind, _, token = header.partition(" ")
    require(kind.lower() == "bearer" and len(token) == 43, "UNAUTHORIZED")
    return digest(token)


def identity(q, key):
    uid = q(
        "SELECT uid FROM sessions WHERE digest=:k AND expires>clock_timestamp() FOR SHARE",
        k=key,
    ).scalar()
    require(uid, "UNAUTHORIZED")
    return uid


def authenticate(header):
    key = bearer(header)
    with transaction() as q:
        identity(q, key)
    return key


def verify(encoded, password):
    try:
        hasher.verify(encoded or dummy, password)
    except VerifyMismatchError:
        raise Rejection("INVALID_LOGIN") from None
    require(encoded, "INVALID_LOGIN")


def issue(q, u):
    token = secrets.token_urlsafe(32)
    q(
        "INSERT INTO sessions VALUES (:k,:u,now()+interval '24 hours')",
        k=digest(token),
        u=u,
    )
    return {"token": token}


def save_profile(q, u, p):
    city = q(
        "SELECT city FROM restaurants WHERE lower(city)=lower(:c) LIMIT 1", c=p.city
    ).scalar()
    require(city, "UNSUPPORTED_CITY")
    old = q("SELECT city FROM profiles WHERE uid=:u", u=u).scalar()
    if old != city:
        q("DELETE FROM addresses WHERE uid=:u", u=u)
    q(
        """INSERT INTO profiles VALUES (:u,:c,:d,:b) ON CONFLICT(uid)
    DO UPDATE SET city=:c,diet=:d,budget=:b""",
        u=u,
        c=city,
        d=p.diet,
        b=p.budget,
    )
    q("DELETE FROM user_allergens WHERE uid=:u", u=u)
    for a in normalize(p.allergens):
        q("INSERT INTO user_allergens VALUES (:u,:a)", u=u, a=a)


def register(p, login=None):
    encoded = hasher.hash(login.password.get_secret_value()) if login else None
    with transaction() as q:
        u = q(
            "INSERT INTO users(email,password_hash) VALUES (:e,:h) ON CONFLICT DO NOTHING RETURNING id",
            e=login.email.lower() if login else None,
            h=encoded,
        ).scalar()
        require(u, "ACCOUNT_UNAVAILABLE")
        save_profile(q, u, p)
        q("INSERT INTO carts(uid) VALUES (:u)", u=u)
        return issue(q, u)


def login(body):
    with transaction() as q:
        user = q(
            "SELECT id,password_hash FROM users WHERE email=:e", e=body.email.lower()
        ).first()
        verify(user.password_hash if user else None, body.password.get_secret_value())
        return issue(q, user.id)


def profile(q, u):
    return dict(
        q(
            """SELECT city,diet,budget,ARRAY(SELECT allergen FROM user_allergens WHERE uid=:u ORDER BY allergen) AS allergens
        FROM profiles WHERE uid=:u""",
            u=u,
        )
        .mappings()
        .one()
    )


def address(q, u):
    row = (
        q("SELECT label,lat,lon AS lng FROM addresses WHERE uid=:u", u=u)
        .mappings()
        .first()
    )
    return dict(row) if row else None


def manage(key, action, body):
    with transaction() as q:
        if action == "logout":
            q("DELETE FROM sessions WHERE digest=:k", k=key)
            return {}
        u = identity(q, key)
        q("SELECT uid FROM carts WHERE uid=:u FOR UPDATE", u=u)
        if action == "restore":
            return dict(profile(q, u), address=address(q, u))
        if action == "profile":
            save_profile(q, u, body)
        elif action == "address":
            q(
                """INSERT INTO addresses VALUES (:u,:label,:lat,:lng)
            ON CONFLICT(uid) DO UPDATE SET label=:label,lat=:lat,lon=:lng""",
                u=u,
                **body.model_dump(),
            )
        elif action == "delete_address":
            q("DELETE FROM addresses WHERE uid=:u", u=u)
        q("UPDATE carts SET version=version+1 WHERE uid=:u", u=u)
        return dict(profile(q, u), address=address(q, u))
