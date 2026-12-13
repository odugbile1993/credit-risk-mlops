"""
Tests for API keys, rate limits, batch scoring and error format.
"""

import pytest
from fastapi.testclient import TestClient

from app.api import MAX_BATCH_SIZE, app
from app.rate_limit import limiter

client = TestClient(app)

BORROWER = {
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


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    """Start every test with no keys set and empty rate counters."""

    monkeypatch.delenv("CREDIT_API_KEYS", raising=False)
    monkeypatch.delenv("CREDIT_API_REQUIRE_KEY", raising=False)
    monkeypatch.delenv("CREDIT_API_RATE_LIMIT", raising=False)
    limiter.reset()
    yield
    limiter.reset()


# ---------------- API keys ----------------


def test_open_mode_when_no_keys_configured():
    response = client.post("/v1/evaluate", json=BORROWER)

    assert response.status_code == 200


def test_missing_key_is_rejected(monkeypatch):
    monkeypatch.setenv("CREDIT_API_KEYS", "acme:secret-1")

    response = client.post("/v1/evaluate", json=BORROWER)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_wrong_key_is_rejected(monkeypatch):
    monkeypatch.setenv("CREDIT_API_KEYS", "acme:secret-1")

    response = client.post(
        "/v1/evaluate",
        json=BORROWER,
        headers={"X-API-Key": "not-the-key"},
    )

    assert response.status_code == 401


def test_valid_key_is_accepted(monkeypatch):
    monkeypatch.setenv("CREDIT_API_KEYS", "acme:secret-1,beta:secret-2")

    for key in ("secret-1", "secret-2"):
        response = client.post(
            "/v1/evaluate",
            json=BORROWER,
            headers={"X-API-Key": key},
        )
        assert response.status_code == 200


def test_keys_required_but_not_configured(monkeypatch):
    monkeypatch.setenv("CREDIT_API_REQUIRE_KEY", "1")

    response = client.post("/v1/evaluate", json=BORROWER)

    assert response.status_code == 503


def test_health_needs_no_key(monkeypatch):
    monkeypatch.setenv("CREDIT_API_KEYS", "acme:secret-1")

    assert client.get("/health").status_code == 200


# ---------------- Rate limits ----------------


def test_rate_limit_is_enforced(monkeypatch):
    monkeypatch.setenv("CREDIT_API_RATE_LIMIT", "3")

    statuses = [
        client.post("/v1/evaluate", json=BORROWER).status_code
        for _ in range(4)
    ]

    assert statuses == [200, 200, 200, 429]


def test_rate_limit_response_has_retry_after(monkeypatch):
    monkeypatch.setenv("CREDIT_API_RATE_LIMIT", "1")

    client.post("/v1/evaluate", json=BORROWER)
    response = client.post("/v1/evaluate", json=BORROWER)

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
    assert response.json()["error"]["code"] == "rate_limited"


def test_rate_limit_is_per_client(monkeypatch):
    monkeypatch.setenv("CREDIT_API_KEYS", "acme:secret-1,beta:secret-2")
    monkeypatch.setenv("CREDIT_API_RATE_LIMIT", "1")

    first = client.post(
        "/v1/evaluate", json=BORROWER, headers={"X-API-Key": "secret-1"}
    )
    blocked = client.post(
        "/v1/evaluate", json=BORROWER, headers={"X-API-Key": "secret-1"}
    )
    other = client.post(
        "/v1/evaluate", json=BORROWER, headers={"X-API-Key": "secret-2"}
    )

    assert first.status_code == 200
    assert blocked.status_code == 429
    assert other.status_code == 200


def test_batch_counts_each_borrower(monkeypatch):
    monkeypatch.setenv("CREDIT_API_RATE_LIMIT", "5")

    ok = client.post(
        "/v1/evaluate/batch", json={"borrowers": [BORROWER] * 5}
    )
    over = client.post("/v1/evaluate", json=BORROWER)

    assert ok.status_code == 200
    assert over.status_code == 429


# ---------------- Batch ----------------


def test_batch_returns_results_in_order():
    risky = {**BORROWER, "times_90_days_late": 4, "monthly_income": 800,
             "dependents": 3}

    response = client.post(
        "/v1/evaluate/batch",
        json={"borrowers": [BORROWER, risky]},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["count"] == 2
    assert body["results"][0]["recommendation"] == "Approve"
    assert body["results"][1]["recommendation"] == "Reject"


def test_batch_size_limits():
    empty = client.post("/v1/evaluate/batch", json={"borrowers": []})
    too_many = client.post(
        "/v1/evaluate/batch",
        json={"borrowers": [BORROWER] * (MAX_BATCH_SIZE + 1)},
    )

    assert empty.status_code == 422
    assert too_many.status_code == 422


# ---------------- Request IDs and errors ----------------


def test_response_carries_request_id():
    response = client.post("/v1/evaluate", json=BORROWER)

    assert response.headers["X-Request-ID"]
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_caller_request_id_is_kept():
    response = client.post(
        "/v1/evaluate",
        json=BORROWER,
        headers={"X-Request-ID": "trace-123"},
    )

    assert response.headers["X-Request-ID"] == "trace-123"
    assert response.json()["request_id"] == "trace-123"


def test_validation_error_format():
    response = client.post("/v1/evaluate", json={**BORROWER, "age": 10})

    assert response.status_code == 422

    error = response.json()["error"]

    assert error["code"] == "invalid_request"
    assert error["message"][0]["field"] == "age"
    assert error["request_id"]


def test_old_paths_still_work():
    assert client.post("/evaluate", json=BORROWER).status_code == 200
    assert client.get("/model-info").status_code == 200
