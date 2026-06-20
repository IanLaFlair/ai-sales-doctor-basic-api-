"""Tiny smoke test demonstrating acceptance criteria 1-4.

Run:  cd server && pip install -r requirements.txt && pip install pytest httpx
      pytest -q
"""

from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


def test_1_list_returns_seven_seeds():
    r = client.get("/leads")
    assert r.status_code == 200
    assert len(r.json()) == 7


def test_2_create_valid_and_reject_bad():
    valid = {
        "name": "Test Lead",
        "company": "Acme",
        "phone": "+65 9000 0000",
        "email": "test@acme.example",
    }
    r = client.post("/leads", json=valid)
    assert r.status_code == 201
    assert r.json()["callStatus"] == "NOT_CALLED"
    assert r.json()["enriched"] is False

    # Missing required fields + bad email -> 422
    bad = {"name": "No Email", "company": "Acme", "phone": "x", "email": "not-an-email"}
    assert client.post("/leads", json=bad).status_code == 422

    # Accept a list too
    r = client.post("/leads", json=[valid, valid])
    assert r.status_code == 201
    assert isinstance(r.json(), list) and len(r.json()) == 2


def test_3_filters():
    fintech = client.get("/leads", params={"industry": "fintech"}).json()  # case-insensitive
    assert all(l["industry"].lower() == "fintech" for l in fintech)

    big = client.get("/leads", params={"headcount": 100}).json()
    assert all(l["headcount"] is not None and l["headcount"] >= 100 for l in big)

    # AND combination
    both = client.get("/leads", params={"industry": "Fintech", "headcount": 100}).json()
    assert all(l["industry"].lower() == "fintech" and l["headcount"] >= 100 for l in both)


def test_4_enrich_fills_and_is_deterministic():
    # 'f6a7b8c9' is seeded with blank jobTitle/industry/headcount.
    blank_id = "f6a7b8c9"

    r1 = client.post(f"/leads/{blank_id}/enrich")
    assert r1.status_code == 200
    enriched = r1.json()
    assert enriched["enriched"] is True
    assert enriched["jobTitle"]
    assert enriched["industry"]
    assert enriched["headcount"] is not None

    # Determinism: re-run enrich on a fresh copy of the same id -> same fields.
    main.LEADS[:] = main.seed_leads()
    r2 = client.post(f"/leads/{blank_id}/enrich").json()
    assert (r2["jobTitle"], r2["industry"], r2["headcount"]) == (
        enriched["jobTitle"],
        enriched["industry"],
        enriched["headcount"],
    )

    # 404 on unknown id
    assert client.post("/leads/deadbeef/enrich").status_code == 404

    # Bulk enrich
    main.LEADS[:] = main.seed_leads()
    rb = client.post("/leads/enrich", json={"leadIds": ["f6a7b8c9", "a7b8c9d0"]})
    assert rb.status_code == 200
    assert all(l["enriched"] for l in rb.json())
