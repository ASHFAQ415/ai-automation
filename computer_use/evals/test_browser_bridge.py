"""Unit & Security Tests for FALTU Browser Bridge (MV3 Extension, zero port 9222)."""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from computer_use.auth import issue_approval_token
from computer_use.form_automation import DataOrigin, ReviewStatus, UserProfile
from computer_use.form_automation.browser_form_engine import run_on_authorized_cdp_tab
from computer_use.models import ProposedAction, RiskTier
from computer_use.policy import evaluate_policy
from computer_use.stop_signal import StopSignal
from faltu_browser_bridge.bridge.adapter import (
    STRICT_ALLOWED_BRIDGE_ACTIONS,
    BridgeRuntime,
    build_review_from_readback,
    map_scan_to_bridge_actions,
)
from faltu_browser_bridge.bridge.browser_bridge import (
    ALLOWED_ACTIONS,
    PolicyError,
    make_upload_action,
    validate_actions,
)

TEST_SECRET = b"browser-bridge-test-secret-key-0123456789"


def _sample_scan(fields: list[dict]) -> dict:
    return {
        "tab": {"id": 42, "url": "https://example.com/apply", "origin": "https://example.com", "title": "Apply"},
        "page": {"fields": fields, "submit_buttons": ["Submit Application"], "captcha": False, "errors": []},
    }


def test_no_submit_click_or_navigate_action_exists() -> None:
    assert ALLOWED_ACTIONS == {"set_text", "select_option", "set_checked", "upload_file"}
    assert STRICT_ALLOWED_BRIDGE_ACTIONS == ALLOWED_ACTIONS
    for forbidden in ("click", "submit", "navigate", "eval", "exec_js"):
        assert forbidden not in ALLOWED_ACTIONS


def test_port_9222_cdp_path_is_disabled() -> None:
    with pytest.raises(RuntimeError, match="9222"):
        run_on_authorized_cdp_tab(UserProfile())


def test_validate_actions_blocks_consent_unknown_and_outside_upload(tmp_path: Path) -> None:
    scan = _sample_scan(
        [
            {"fid": "f1", "type": "text", "label": "Phone", "name": "phone", "required": True, "disabled": False, "hidden": False},
            {"fid": "f2", "type": "checkbox", "label": "I agree to terms", "name": "agree", "required": True, "disabled": False, "hidden": False},
            {"fid": "f3", "type": "file", "label": "Resume", "name": "resume", "required": True, "disabled": False, "hidden": False, "accept": ".pdf"},
        ]
    )
    with pytest.raises(PolicyError):
        validate_actions([{"type": "click", "fid": "f1"}], scan)
    with pytest.raises(PolicyError):
        validate_actions([{"type": "set_text", "fid": "nope", "value": "x"}], scan)
    with pytest.raises(PolicyError, match="consent"):
        validate_actions([{"type": "set_checked", "fid": "f2", "value": True}], scan)
    with pytest.raises(PolicyError):
        validate_actions([{"type": "upload_file", "fid": "f1"}], scan)

    approved = tmp_path / "approved"
    approved.mkdir()
    outside = tmp_path / "secret.pdf"
    outside.write_bytes(b"%PDF-1.4")
    with pytest.raises(PolicyError, match="outside"):
        make_upload_action("f3", str(outside), str(approved))


def test_map_and_readback_review_and_fresher_safety(tmp_path: Path) -> None:
    approved = tmp_path / "resumes"
    approved.mkdir()
    pdf = approved / "my_resume.pdf"
    pdf.write_bytes(b"%PDF-1.4\nresume")

    prof = UserProfile(primary_resume=str(pdf), is_fresher=True)
    prof.set_value("phone", "9876543210", origin=DataOrigin.VERIFIED)
    prof.set_value("notice_period", "15 days", origin=DataOrigin.VERIFIED)

    scan = _sample_scan(
        [
            {"fid": "f1", "type": "tel", "label": "Phone *", "name": "phone", "required": True, "disabled": False, "hidden": False, "value": ""},
            {"fid": "f2", "type": "text", "label": "Total Experience *", "name": "total_exp", "required": True, "disabled": False, "hidden": False, "value": ""},
            {"fid": "f3", "type": "select", "label": "Notice Period", "name": "notice", "required": False, "disabled": False, "hidden": False, "options": ["Immediate", "15 days"], "value": ""},
            {"fid": "f4", "type": "file", "label": "Resume *", "name": "resume", "required": True, "disabled": False, "hidden": False, "accept": ".pdf", "value": ""},
            {"fid": "f5", "type": "checkbox", "label": "I agree and declare accurate", "name": "agree", "required": True, "disabled": False, "hidden": False, "value": ""},
            {"fid": "f6", "type": "password", "label": "Password", "name": "pw", "required": True, "disabled": False, "hidden": False, "value": ""},
        ]
    )
    actions, missing, notes, intended = map_scan_to_bridge_actions(scan, prof, approved_resume_dir=approved)
    act_fids = {a["fid"] for a in actions}
    assert "f1" in act_fids and "f3" in act_fids and "f4" in act_fids
    assert "f2" not in act_fids  # Fresher: never invent experience=1
    assert "f5" not in act_fids  # Consent untouched
    assert "f6" not in act_fids  # Password never touched
    assert "Total Experience *" in missing

    # Read-back mismatch flags yellow (NEEDS_ATTENTION)
    verify_scan = _sample_scan(
        [
            {"fid": "f1", "type": "tel", "label": "Phone *", "name": "phone", "required": True, "disabled": False, "hidden": False, "value": "9876543210"},
            {"fid": "f3", "type": "select", "label": "Notice Period", "name": "notice", "required": False, "disabled": False, "hidden": False, "value": "Immediate"},
        ]
    )
    summary = build_review_from_readback(verify_scan, intended, missing)
    by_id = {e.field_id: e for e in summary.entries}
    assert by_id["f1"].status == ReviewStatus.VERIFIED
    assert by_id["f3"].status == ReviewStatus.NEEDS_ATTENTION


def test_bridge_policy_stop_signal_and_pii_free_audit(tmp_path: Path) -> None:
    db = tmp_path / "bridge.sqlite"
    stop = StopSignal()

    # Policy allows browser.scan read-only, requires token for browser.fill
    d_scan = evaluate_policy(
        ProposedAction(action_type="browser.scan", target_app="browser", risk_tier=RiskTier.READ_ONLY),
        allowed_roots=[tmp_path],
        stop_signal=stop,
        dry_run=False,
    )
    assert d_scan.allowed is True

    fill_act = ProposedAction(action_type="browser.fill", target_app="browser", mutating=True, risk_tier=RiskTier.IRREVERSIBLE)
    d_fill_no_tok = evaluate_policy(fill_act, allowed_roots=[tmp_path], stop_signal=stop, dry_run=False, secret=TEST_SECRET, db_path=db)
    assert d_fill_no_tok.allowed is False

    tok = issue_approval_token(fill_act, secret=TEST_SECRET)
    d_fill_ok = evaluate_policy(fill_act, allowed_roots=[tmp_path], stop_signal=stop, dry_run=False, approval_token=tok, secret=TEST_SECRET, db_path=db)
    assert d_fill_ok.allowed is True

    # Audit strips PII values & file bytes
    rt = BridgeRuntime(db_path=db, stop_signal=stop)
    rt._handle_bridge_event({"event": "apply", "origin": "https://example.com", "value": "SUPER_SECRET_PHONE", "b64": "BASE64_RESUME"})
    with sqlite3.connect(str(db)) as conn:
        raw = json.dumps(conn.execute("SELECT detail_json FROM cu_audit").fetchall())
    assert "SUPER_SECRET_PHONE" not in raw
    assert "BASE64_RESUME" not in raw
