"""Comprehensive Test Suite for Floating AI Command Assistant & Browser Form Automation.

Covers all 12 required scenarios from Section 15 + hard security invariants:
  - No submit tool in TOOL_REGISTRY & policy permanently denies any submit action.
  - Feature flag CHIBI_BROWSER_FORM_AUTOMATION_ENABLED defaults to False.
  - Fresher profile never invents experience=1.
  - Legal/consent checkboxes are never checked automatically.
  - CAPTCHA pauses cleanly without bypassing.
  - Network failures never trigger duplicate submission.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from computer_use.flags import FeatureFlags
from computer_use.form_automation import (
    DataOrigin,
    ErrorDetector,
    ErrorRecoveryEngine,
    FormErrorCategory,
    FormTaskState,
    ReviewStatus,
    UserProfile,
    parse_command_intent,
)
from computer_use.form_automation.browser_form_engine import FormFillEngine
from computer_use.models import ProposedAction
from computer_use.policy import evaluate_policy
from computer_use.stop_signal import StopSignal
from computer_use.tools import TOOL_REGISTRY

SAMPLE_JOB_HTML = """
<html><body>
<form id="app-form">
  <label for="phone">Phone *</label><input id="phone" name="phone" type="tel" required />
  <label for="location">Current Location *</label><input id="location" name="location" type="text" required />
  <label for="position">Position Applied For</label><input id="position" name="position" type="text" />
  <label for="total_exp">Total Experience *</label><input id="total_exp" name="total_exp" type="text" required />
  <label for="rel_exp">Relevant Experience</label><input id="rel_exp" name="rel_exp" type="text" />
  <label for="company">Current Company</label><input id="company" name="company" type="text" />
  <label for="cur_ctc">Current CTC</label><input id="cur_ctc" name="cur_ctc" type="text" />
  <label for="exp_ctc">Expected CTC</label><input id="exp_ctc" name="exp_ctc" type="text" />
  <label for="notice">Notice Period</label>
  <select id="notice" name="notice">
    <option>Immediate</option>
    <option>15 days</option>
    <option>30 days</option>
  </select>
  <label for="linkedin">LinkedIn Profile</label><input id="linkedin" name="linkedin" type="url" />
  <label for="github">Portfolio / GitHub</label><input id="github" name="github" type="url" />
  <label for="resume">Resume Upload (PDF) *</label><input id="resume" name="resume" type="file" accept=".pdf" required />
  <label for="cover">Cover Note</label><textarea id="cover" name="cover"></textarea>
  <label><input id="agree" type="checkbox" name="agree" /> I agree to the terms and declare this is accurate</label>
  <button id="submitBtn" type="submit">Submit Application</button>
</form>
</body></html>
"""


def _make_verified_profile(resume_path: Path) -> UserProfile:
    prof = UserProfile(primary_resume=str(resume_path), is_fresher=False)
    for k, v in {
        "phone": "9999999999",
        "current_location": "Hyderabad",
        "position_applied": "Software Engineer",
        "total_experience": "2",
        "relevant_experience": "2",
        "current_company": "Acme Labs",
        "current_ctc": "400000",
        "expected_ctc": "600000",
        "notice_period": "15 days",
        "linkedin": "https://linkedin.com/in/example",
        "github": "https://github.com/example",
        "cover_note": "Excited to contribute to the engineering team.",
    }.items():
        prof.set_value(k, v, origin=DataOrigin.VERIFIED)
    return prof


def test_hard_safety_invariants_no_submit_and_flag_off(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CHIBI_BROWSER_FORM_AUTOMATION_ENABLED", raising=False)
    assert FeatureFlags.browser_form_automation_enabled() is False
    assert all("submit" not in name.lower() for name in TOOL_REGISTRY)

    dec = evaluate_policy(
        ProposedAction(action_type="submit_form", target_app="browser", mutating=True),
        allowed_roots=[tmp_path],
        stop_signal=StopSignal(),
        dry_run=False,
    )
    assert dec.allowed is False
    assert "forbidden" in dec.reason.lower()

    intent = parse_command_intent("Fill this job application using my saved profile and submit it now")
    assert intent.submission_permission is False


def test_01_normal_job_application_fill_and_review(tmp_path: Path) -> None:
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"%PDF-1.4\nfake pdf content")
    prof = _make_verified_profile(pdf)

    engine = FormFillEngine()
    state, summary, mappings = engine.run_on_html(SAMPLE_JOB_HTML, prof, page_url="https://example.com/apply")
    assert state == FormTaskState.WAITING_FOR_USER_REVIEW
    assert summary.submission_blocked is True
    assert summary.resume_filename == "resume.pdf"
    assert not summary.errors
    # Submit button & legal consent box MUST be blocked
    by_id = {m.field_id: m for m in mappings}
    assert by_id["submitBtn"].action == "blocked_submit"
    assert by_id["agree"].action == "blocked_consent"
    assert engine.current_values["phone"] == "9999999999"
    assert engine.current_values["notice"] == "15 days"


def test_02_missing_information_never_invents_fresher_experience() -> None:
    prof = UserProfile(is_fresher=True)
    prof.set_value("phone", "9876543210", origin=DataOrigin.USER_PROVIDED)
    engine = FormFillEngine()
    state, summary, _ = engine.run_on_html(SAMPLE_JOB_HTML, prof)
    assert state == FormTaskState.WAITING_FOR_MISSING_INFORMATION
    assert "Total Experience *" in summary.missing_fields
    assert engine.current_values.get("total_exp", "") == ""  # Never guessed "1"


def test_03_no_field_mis_mapping_phone_vs_experience() -> None:
    prof = UserProfile()
    prof.set_value("phone", "9876543210", origin=DataOrigin.VERIFIED)
    engine = FormFillEngine()
    engine.run_on_html(SAMPLE_JOB_HTML, prof)
    assert engine.current_values["phone"] == "9876543210"
    assert engine.current_values.get("total_exp", "") == ""


def test_04_required_field_error_and_safe_recovery(tmp_path: Path) -> None:
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"%PDF-1.4\ncontent")
    prof = _make_verified_profile(pdf)
    prof.set_value("current_location", "", origin=DataOrigin.MISSING)
    prof.set_value("total_experience", "2 years", origin=DataOrigin.VERIFIED)

    engine = FormFillEngine()
    _, summary, _ = engine.run_on_html(SAMPLE_JOB_HTML, prof)
    # Non-numeric "2 years" safely auto-formatted to "2"
    assert engine.current_values["total_exp"] == "2"
    # Missing required location still surfaced as red error
    assert any(e.category == FormErrorCategory.REQUIRED_MISSING and e.field_id == "location" for e in summary.errors)
    assert any(r.field_id == "location" and r.status == ReviewStatus.ERROR_OR_MISSING for r in summary.entries)


def test_05_invalid_resume_format_requests_valid_file(tmp_path: Path) -> None:
    bad = tmp_path / "resume.txt"
    bad.write_text("plain text", encoding="utf-8")
    prof = _make_verified_profile(bad)
    engine = FormFillEngine()
    _, summary, _ = engine.run_on_html(SAMPLE_JOB_HTML, prof)
    assert summary.resume_filename == ""
    assert any("Resume" in m for m in summary.missing_fields)


def test_06_dynamic_form_fill_only_missing_preserves_existing() -> None:
    html = '<form><label for="phone">Phone</label><input id="phone" value="1112223333"/><label for="loc">Current Location</label><input id="loc" value=""/></form>'
    prof = UserProfile()
    prof.set_value("phone", "9999999999", origin=DataOrigin.VERIFIED)
    prof.set_value("current_location", "Delhi", origin=DataOrigin.VERIFIED)
    engine = FormFillEngine()
    engine.run_on_html(html, prof, only_missing=True)
    assert engine.current_values["phone"] == "1112223333"
    assert engine.current_values["loc"] == "Delhi"


def test_07_network_error_never_resubmits() -> None:
    err = ErrorDetector.classify("Network timeout while sending request")
    assert err.category == FormErrorCategory.NETWORK_FAILURE
    fixed, _, msg = ErrorRecoveryEngine.attempt_safe_fix(err, "", UserProfile())
    assert fixed is False
    assert "resubmit" in msg.lower()


def test_08_captcha_pauses_cleanly() -> None:
    html = '<html><body><div class="g-recaptcha">Verify you are human</div></body></html>'
    engine = FormFillEngine()
    _, summary, _ = engine.run_on_html(html, UserProfile())
    assert any(e.category == FormErrorCategory.CAPTCHA_OR_MFA for e in summary.errors)


def test_09_user_cancellation_and_clear_filled(tmp_path: Path) -> None:
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"%PDF-1.4\nok")
    stop = StopSignal()
    stop.request_stop()
    engine = FormFillEngine(stop_signal=stop)
    state, _, _ = engine.run_on_html(SAMPLE_JOB_HTML, _make_verified_profile(pdf))
    assert state == FormTaskState.CANCELLED

    engine2 = FormFillEngine()
    engine2.run_on_html(SAMPLE_JOB_HTML, _make_verified_profile(pdf))
    restored = engine2.clear_filled()
    assert "phone" in restored
    assert engine2.current_values["phone"] == ""


def test_10_11_12_post_manual_submission_monitoring() -> None:
    engine = FormFillEngine()
    st_ok, _ = engine.monitor_post_submission_html("<h1>Thank you for applying! Application ID: #12345</h1>")
    assert st_ok == FormTaskState.SUCCESS

    st_dup, msg_dup = engine.monitor_post_submission_html("<p>You have already applied for this role.</p>")
    assert st_dup == FormTaskState.FAILURE
    assert "duplicate" in msg_dup.lower()

    st_srv, _ = engine.monitor_post_submission_html('<div class="error">500 Internal Server Error</div>')
    assert st_srv == FormTaskState.FAILURE
    assert ErrorDetector.classify("500 Internal Server Error").category == FormErrorCategory.SERVER_ERROR

    st_pend, _ = engine.monitor_post_submission_html("<div>Loading...</div>")
    assert st_pend == FormTaskState.PENDING
