import secrets
from datetime import time

import httpx

import catalogue
from test_transport import PROFILE
from test_transport import server_url as server_url


def test_registered_user(url, monkeypatch):
    monkeypatch.setattr(catalogue, "local_time", lambda: time(19))
    credentials = {
        "email": secrets.token_hex(10) + "@example.org",
        "password": secrets.token_hex(20),
    }
    with httpx.Client(base_url=url, trust_env=False, timeout=20) as h:
        token = h.post("/api/signup", json=dict(credentials, profile=PROFILE)).json()[
            "token"
        ]
        h.headers["Authorization"] = "Bearer " + token
        assert h.get("/api/profile").json()["diet"] == "veg"
        assert (
            h.put("/api/address", json={"label": "Door", "lat": 13, "lng": 77}).json()[
                "address"
            ]["label"]
            == "Door"
        )
        assert h.delete("/api/address").json()["address"] is None
        assert h.put("/api/profile", json=dict(PROFILE, budget=200)).is_success
        assert h.post("/api/logout", json={}).is_success
        assert h.get("/api/profile").status_code == 401
        assert (
            h.post(
                "/api/login", json=dict(credentials, password="wrongpassword123")
            ).status_code
            == 401
        )
        h.headers["Authorization"] = (
            "Bearer " + h.post("/api/login", json=credentials).json()["token"]
        )
        assert h.get("/api/profile").json()["budget"] == 200
        assert h.post(
            "/api/add_to_cart", json={"dish_id": "D0001", "quantity": 6}
        ).is_success
        t = {
            "confirmation_id": h.post("/api/preview_order", json={}).json()["data"][
                "confirmation_id"
            ]
        }
        assert (
            h.post("/api/approve_high_value", json=t).json()["code"]
            == "REAUTH_REQUIRED"
        )
        assert h.post(
            "/api/approve", json=dict(t, password=credentials["password"])
        ).is_success
        assert h.post("/api/place_order", json=t).is_success
