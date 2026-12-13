"""
Tests for the Credit Decision API.
"""

from fastapi.testclient import TestClient

import pytest

from app.api import app
from app.rate_limit import limiter

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.delenv("CREDIT_API_KEYS", raising=False)
    monkeypatch.delenv("CREDIT_API_REQUIRE_KEY", raising=False)
    monkeypatch.delenv("CREDIT_API_RATE_LIMIT", raising=False)
    limiter.reset()
    yield
    limiter.reset()

GOOD_BORROWER = {
    "revolving_utilization": 0.5,
    "age": 35,
    "past_due_30_59": 0,
    "debt_ratio": 0.4,
    "monthly_income": 5000,
    "open_credit_lines": 5,
    "times_90_days_late": 0,
    "real_estate_loans": 1,
    "past_due_60_89": 0,
    "dependents": 2,
}

RISKY_BORROWER = {
    "revolving_utilization": 1.5,
    "age": 20,
    "past_due_30_59": 0,
    "debt_ratio": 6,
    "monthly_income": 800,
    "open_credit_lines": 5,
    "times_90_days_late": 4,
    "real_estate_loans": 1,
    "past_due_60_89": 0,
    "dependents": 3,
}


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model_available": True,
    }


def test_model_info():
    response = client.get("/v1/model-info")

    assert response.status_code == 200
    assert response.json()["decision_threshold"] == 0.20


def test_evaluate_good_borrower_is_approved():
    response = client.post("/v1/evaluate", json=GOOD_BORROWER)

    assert response.status_code == 200

    body = response.json()

    assert body["recommendation"] == "Approve"
    assert body["approved"] is True
    assert body["prediction"]["risk_band"] == "Low Risk"
    assert 0 <= body["prediction"]["probability"] <= 1
    assert body["alerts"] == []
    assert len(body["explanations"]) == 3


def test_evaluate_risky_borrower_is_rejected():
    response = client.post("/v1/evaluate", json=RISKY_BORROWER)

    assert response.status_code == 200

    body = response.json()

    assert body["recommendation"] == "Reject"
    assert body["approved"] is False
    assert body["prediction"]["prediction"] == 1

    rule_ids = {alert["rule_id"] for alert in body["alerts"]}

    assert "BR-002" in rule_ids
    assert "BR-004" in rule_ids


def test_evaluate_respects_top_n():
    response = client.post(
        "/v1/evaluate",
        params={"top_n": 5},
        json=GOOD_BORROWER,
    )

    assert response.status_code == 200
    assert len(response.json()["explanations"]) == 5


def test_evaluate_rejects_invalid_input():
    response = client.post(
        "/v1/evaluate",
        json={**GOOD_BORROWER, "age": 10},
    )

    assert response.status_code == 422


def test_evaluate_rejects_missing_field():
    payload = dict(GOOD_BORROWER)
    del payload["monthly_income"]

    response = client.post("/v1/evaluate", json=payload)

    assert response.status_code == 422
