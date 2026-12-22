"""Run with the mock server up on port 9000:  python -m pytest -q"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_order_returns_pending_and_checkout_url():
    r = client.post("/orders", json={"amount_paise": 10000, "note": "test"})
    assert r.status_code == 201
    body = r.json()
    assert body["state"] == "PENDING"
    assert body["checkout_url"].startswith("http")


def test_order_can_be_fetched_with_stored_amount():
    created = client.post("/orders", json={"amount_paise": 25000}).json()
    r = client.get(f"/orders/{created['merchant_order_id']}")
    assert r.status_code == 200
    assert r.json()["amount_paise"] == 25000


def test_zero_and_negative_amounts_rejected():
    assert client.post("/orders", json={"amount_paise": 0}).status_code == 422
    assert client.post("/orders", json={"amount_paise": -5}).status_code == 422


def test_unknown_order_is_404():
    assert client.get("/orders/DOES_NOT_EXIST").status_code == 404