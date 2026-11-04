"""Tests ensuring TEST_MODE fails closed outside of pytest execution.

Security Contract (Task 5 / P5 Remediation):
- Setting TEST_MODE=True without PYTEST_CURRENT_TEST must NEVER bypass auth.
- Class B safety bypasses (require_api_key, payment webhook signatures, in-process app loading)
  must fail closed when running outside pytest.
"""
import pytest
from fastapi.testclient import TestClient

from app.config import bypass_allowed, settings, under_pytest
from app.services.build_verifier import load_fastapi_app
from main import app


def test_under_pytest_and_bypass_allowed_defaults():
    # Inside pytest run, under_pytest() must be True
    assert under_pytest() is True
    # When settings.TEST_MODE is True under pytest, bypass_allowed is True
    if settings.TEST_MODE:
        assert bypass_allowed() is True


def test_auth_fails_closed_when_not_under_pytest(monkeypatch):
    """When TEST_MODE=True but PYTEST_CURRENT_TEST is absent, unauthenticated request gets 401."""
    monkeypatch.setattr(settings, "TEST_MODE", True)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)

    assert under_pytest() is False
    assert bypass_allowed() is False

    client = TestClient(app)
    # Requesting protected endpoint without X-Api-Key must return 401
    resp = client.get("/api/dots")
    assert resp.status_code == 401, f"Expected 401 but got {resp.status_code}: {resp.text}"


def test_payment_webhook_fails_closed_when_not_under_pytest(monkeypatch):
    """When TEST_MODE=True but PYTEST_CURRENT_TEST is absent, mock payment or invalid signature is rejected."""
    monkeypatch.setattr(settings, "TEST_MODE", True)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)

    assert bypass_allowed() is False

    client = TestClient(app)
    # 1. MOCK provider should be rejected with 401
    resp = client.post(
        "/api/payments/webhook",
        json={"provider": "MOCK", "event_id": "test_evt", "lead_id": 1, "amount": 1000},
    )
    assert resp.status_code == 401

    # 2. RAZORPAY provider with missing/invalid signature should be rejected with 401
    resp_rzp = client.post(
        "/api/payments/webhook",
        json={"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_123"}}}},
        headers={"X-Razorpay-Signature": "invalid_sig"},
    )
    assert resp_rzp.status_code in (400, 401, 422)


def test_build_verifier_in_process_loading_fails_closed_when_not_under_pytest(monkeypatch, tmp_path):
    """When TEST_MODE=True but PYTEST_CURRENT_TEST is absent, in-process loading raises RuntimeError."""
    monkeypatch.setattr(settings, "TEST_MODE", True)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)

    assert bypass_allowed() is False

    fake_project = tmp_path / "fake_project"
    fake_project.mkdir()
    (fake_project / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()")

    with pytest.raises(RuntimeError, match="restricted to explicit TEST_MODE under pytest"):
        load_fastapi_app(fake_project)
