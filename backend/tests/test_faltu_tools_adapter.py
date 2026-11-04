"""Unit tests for FALTU Hermes Tools adapter (hermes/tools/faltu_tools.py)."""
from __future__ import annotations

import json
from unittest.mock import patch

import sys
from pathlib import Path

# Add hermes directory to sys.path so tools can be imported
HERMES_DIR = Path(__file__).resolve().parent.parent.parent / "hermes"
if str(HERMES_DIR) not in sys.path:
    sys.path.insert(0, str(HERMES_DIR))

from tools.faltu_tools import (
    handle_faltu_lead_summary,
    handle_faltu_build_summary,
    handle_faltu_backend_status,
    handle_faltu_propose_build,
    check_faltu_available,
)


def test_faltu_tools_available():
    assert check_faltu_available() is True


def test_faltu_lead_summary_invalid_arg():
    res = json.loads(handle_faltu_lead_summary({"lead_id": "not-an-int"}))
    assert "error" in res
    assert "integer" in res["error"]


@patch("tools.faltu_tools._make_request")
def test_faltu_lead_summary_success(mock_make_req):
    mock_make_req.return_value = {
        "lead_id": 42,
        "status": "QUALIFIED",
        "temperature": "HOT",
        "score": 92,
        "payment_status": "ADVANCE_PAID",
        "requirement_untrusted": "Build a dental clinic billing software",
        "latest_plan_status": "APPROVED",
        "latest_plan_title_untrusted": "Automated Dental POS",
    }
    raw = handle_faltu_lead_summary({"lead_id": 42})
    res = json.loads(raw)

    assert res["lead_id"] == 42
    assert res["status"] == "QUALIFIED"
    assert res["score"] == 92
    assert res["payment_status"] == "ADVANCE_PAID"
    assert "[SAFETY]" in res["notice"]
    assert "requirement_untrusted_data" in res


@patch("tools.faltu_tools._make_request")
def test_faltu_build_summary_success(mock_make_req):
    mock_make_req.return_value = {
        "lead_id": 42,
        "build_id": 88,
        "status": "COMPLETED",
        "progress_percent": 100,
        "verification_passed": True,
        "completed_at": "2026-10-17T20:00:00Z",
    }
    raw = handle_faltu_build_summary({"lead_id": 42})
    res = json.loads(raw)

    assert res["lead_id"] == 42
    assert res["build_id"] == 88
    assert res["verification_passed"] is True


@patch("tools.faltu_tools._make_request")
def test_faltu_backend_status_ready(mock_make_req):
    mock_make_req.return_value = {
        "status": "APPLICATION_HEALTHY",
        "checks": {"database": True, "wal_mode": True, "projects_storage": True},
    }
    raw = handle_faltu_backend_status({})
    res = json.loads(raw)

    assert res["ready"] is True
    assert res["status"] == "APPLICATION_HEALTHY"
    assert res["checks"]["database"] is True


@patch("tools.faltu_tools._make_request")
def test_faltu_propose_build_prerequisites(mock_make_req):
    # Test when prerequisites ARE met
    mock_make_req.return_value = {
        "lead_id": 10,
        "payment_status": "ADVANCE_PAID",
        "latest_plan_status": "APPROVED",
    }
    raw = handle_faltu_propose_build({"lead_id": 10, "plan_summary": "Full Stack Clinic System"})
    res = json.loads(raw)

    assert res["prerequisites"]["ready_for_execution"] is True
    assert len(res["unmet_conditions"]) == 0

    # Test when plan is UNAPPROVED and UNPAID
    mock_make_req.return_value = {
        "lead_id": 11,
        "payment_status": "UNPAID",
        "latest_plan_status": "PENDING",
    }
    raw2 = handle_faltu_propose_build({"lead_id": 11, "plan_summary": "E-Commerce Store"})
    res2 = json.loads(raw2)

    assert res2["prerequisites"]["ready_for_execution"] is False
    assert len(res2["unmet_conditions"]) == 2
