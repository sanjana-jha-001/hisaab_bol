"""API tests. Each test starts with an empty database."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import Base, engine

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def work(employer, day, amount, hours=8, description="w"):
    return client.post("/api/transactions", json={
        "employer": employer, "date": str(day), "kind": "work", "subtype": "wage",
        "amount": amount, "hours_worked": hours, "description": description,
    })


def payment(employer, day, amount, subtype="payment", description="p"):
    return client.post("/api/transactions", json={
        "employer": employer, "date": str(day), "kind": "payment", "subtype": subtype,
        "amount": amount, "description": description,
    })


def employer_named(name):
    return next(e for e in client.get("/api/employers").json() if e["name"] == name)


TODAY = date.today()


# ---- Health and root ----

def test_health_endpoint():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "app": "hisaab-bol"}


def test_root_endpoint():
    assert client.get("/").json()["docs"] == "/docs"


# ---- Extraction endpoint ----

@pytest.mark.parametrize("body", [{"text": ""}, {"text": "   "}, {}, {"text": 123}])
def test_extract_rejects_empty_or_invalid_input(body):
    r = client.post("/api/extract", json=body)
    assert r.status_code == 400
    assert r.json()["detail"] == "Please provide voice transcript or text."


def test_extract_returns_draft_and_saves_nothing():
    r = client.post("/api/extract", json={"text": "Aaj Sharma ji ke yahan 8 ghante kaam kiya, 700 rupaye milenge."})
    assert r.status_code == 200 and r.json()["amount"] == 700
    assert client.get("/api/transactions").json() == []


# ---- Creating transactions: valid and invalid ----

def test_valid_work_entry_is_created():
    r = work("Sharma Ji", TODAY, 700)
    assert r.status_code == 201
    body = r.json()
    assert body["employer"] == "Sharma Ji" and body["amount"] == 700 and body["id"]


def test_advance_is_a_valid_payment():
    assert payment("Sharma Ji", TODAY, 500, subtype="advance").status_code == 201


@pytest.mark.parametrize("override", [
    {"subtype": "payment"},                       # work must be subtype wage
    {"kind": "payment", "subtype": "wage"},       # payment cannot be wage
    {"amount": 0},
    {"amount": -100},
    {"amount": 10_000_001},
    {"hours_worked": 0},
    {"hours_worked": 25},
    {"employer": "A"},                            # shorter than 2 characters
    {"kind": "loan"},
    {"date": "29-11-2026"},
    {"description": "x" * 1001},
])
def test_invalid_transaction_is_rejected(override):
    base = {"employer": "Sharma Ji", "date": str(TODAY), "kind": "work", "subtype": "wage",
            "amount": 700, "hours_worked": 8, "description": ""}
    r = client.post("/api/transactions", json={**base, **override})
    assert r.status_code == 422


def test_missing_required_field_is_rejected():
    r = client.post("/api/transactions", json={"employer": "Sharma Ji", "date": str(TODAY),
                                               "kind": "work", "subtype": "wage"})
    assert r.status_code == 422


def test_payment_with_hours_is_rejected():
    r = client.post("/api/transactions", json={
        "employer": "Sharma Ji", "date": str(TODAY), "kind": "payment", "subtype": "payment",
        "amount": 100, "hours_worked": 5,
    })
    assert r.status_code == 422
    assert "Payments cannot have hours" in r.text


# ---- Employer aliases ----

def test_hindi_and_messy_spelling_reuse_same_employer():
    work("Sharma Ji", TODAY, 700)
    work("शर्मा जी", TODAY, 800)
    work("  sharma   JI ", TODAY, 900)
    sharma = [e for e in client.get("/api/employers").json() if "sharma" in e["name"].lower() or "शर्मा" in e["name"]]
    assert len(sharma) == 1
    assert sharma[0]["transaction_count"] == 3


def test_different_employers_stay_separate():
    work("Sharma Ji", TODAY, 700)
    work("Ramesh Ji", TODAY, 800)
    assert len(client.get("/api/employers").json()) == 2


# ---- Balances (expected values calculated by hand) ----

def test_balances_match_hand_calculation():
    # Sharma: work 700; payment 100; payment 50; advance 500; payment 100
    work("Sharma Ji", TODAY, 700)
    payment("Sharma Ji", TODAY, 100)
    payment("शर्मा जी", TODAY, 50)
    payment("Sharma Ji", TODAY, 500, subtype="advance")
    payment("Sharma Ji", TODAY, 100)
    s = employer_named("Sharma Ji")
    assert s["total_earned"] == 700
    assert s["total_received"] == 750
    assert s["outstanding"] == -50
    assert s["transaction_count"] == 5


def test_advance_counts_as_received_not_earned():
    payment("Ramesh Ji", TODAY, 1000, subtype="advance")
    r = employer_named("Ramesh Ji")
    assert r["total_earned"] == 0
    assert r["total_received"] == 1000
    assert r["outstanding"] == -1000


def test_employers_are_calculated_independently():
    work("Employer A", TODAY, 1000)
    payment("Employer A", TODAY, 500)
    work("Employer B", TODAY, 2000)
    assert employer_named("Employer A")["outstanding"] == 500
    assert employer_named("Employer B")["outstanding"] == 2000


# ---- Transaction list ----

def test_transactions_listed_newest_first():
    work("Sharma Ji", TODAY - timedelta(days=1), 100)
    work("Sharma Ji", TODAY, 200)
    rows = client.get("/api/transactions").json()
    assert rows[0]["amount"] == 200


@pytest.mark.parametrize("limit", [0, 501])
def test_transactions_limit_out_of_range_is_rejected(limit):
    assert client.get(f"/api/transactions?limit={limit}").status_code == 422


# ---- Weekly summary ----

def test_weekly_window_is_seven_days_inclusive():
    end = date(2026, 11, 29)
    work("Boundary", end - timedelta(days=6), 111)   # first day of window: included
    work("Boundary", end - timedelta(days=7), 999)   # day before window: excluded
    w = client.get(f"/api/summary/weekly?end={end}").json()
    assert w["start_date"] == str(end - timedelta(days=6))
    assert w["total_earned"] == 111


def test_weekly_default_returns_200():
    assert client.get("/api/summary/weekly").status_code == 200


# ---- Delete ----

def test_delete_work_reduces_earned_and_payment_reduces_received():
    w = work("Sharma Ji", TODAY, 700).json()
    p = payment("Sharma Ji", TODAY, 300).json()
    assert client.delete(f"/api/transactions/{p['id']}").status_code == 204
    s = employer_named("Sharma Ji")
    assert s["total_received"] == 0 and s["total_earned"] == 700
    assert client.delete(f"/api/transactions/{w['id']}").status_code == 204
    assert employer_named("Sharma Ji")["total_earned"] == 0


def test_delete_missing_transaction_returns_404():
    r = client.delete("/api/transactions/99999999")
    assert r.status_code == 404
    assert r.json()["detail"] == "Transaction not found"


def test_deleting_twice_returns_404():
    t = work("Sharma Ji", TODAY, 700).json()
    assert client.delete(f"/api/transactions/{t['id']}").status_code == 204
    assert client.delete(f"/api/transactions/{t['id']}").status_code == 404
