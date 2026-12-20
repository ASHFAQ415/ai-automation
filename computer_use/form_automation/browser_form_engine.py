"""Autonomous Form-Filling Engine & Pre-Submission Review Builder.

HARD SAFETY BOUNDARIES:
  - Never clicks any Submit button.
  - Never checks consent/legal/eligibility checkboxes.
  - Respects StopSignal before every action.
  - Wraps all webpage text as untrusted data.
  - Works on both live isolated Playwright pages AND offline HTML fixtures for testing.
"""
from __future__ import annotations

from pathlib import Path

from computer_use.form_automation.error_recovery import (
    ErrorDetector,
    ErrorRecoveryEngine,
    ValidationEngine,
)
from computer_use.form_automation.form_detector import (
    FieldMapper,
    FormDetector,
    PageInspector,
)
from computer_use.form_automation.models import (
    DataOrigin,
    FieldMapping,
    FormErrorCategory,
    FormErrorItem,
    FormField,
    FormReviewSummary,
    FormTaskState,
    ReviewEntry,
    ReviewStatus,
)
from computer_use.form_automation.profile import UserProfile
from computer_use.stop_signal import StopSignal

_SECTION_MAP = {
    "full_name": "PERSONAL",
    "email": "PERSONAL",
    "phone": "PERSONAL",
    "current_location": "PERSONAL",
    "address": "PERSONAL",
    "position_applied": "JOB",
    "total_experience": "JOB",
    "relevant_experience": "JOB",
    "current_company": "JOB",
    "current_ctc": "JOB",
    "expected_ctc": "JOB",
    "notice_period": "JOB",
    "degree": "JOB",
    "university": "JOB",
    "graduation_year": "JOB",
    "skills": "JOB",
    "linkedin": "PROFILES",
    "github": "PROFILES",
    "portfolio": "PROFILES",
    "resume": "DOCUMENTS",
    "cover_note": "COVER_NOTE",
}


class FormFillEngine:
    """Runs the explicit state machine from inspection through pre-submission review."""

    def __init__(self, stop_signal: StopSignal | None = None) -> None:
        self.stop_signal = stop_signal or StopSignal()
        self.state: FormTaskState = FormTaskState.IDLE
        self.filled_history: dict[str, str] = {}  # field_id -> previous_value (for Undo/Clear)
        self.current_values: dict[str, str] = {}

    def _check_stop(self) -> bool:
        if self.stop_signal.is_stopped():
            self.state = FormTaskState.CANCELLED
            return True
        return False

    def run_on_html(
        self,
        html: str,
        profile: UserProfile,
        page_url: str = "",
        page_title: str = "",
        only_missing: bool = False,
        include_cover_note: bool = True,
    ) -> tuple[FormTaskState, FormReviewSummary, list[FieldMapping]]:
        """Execute inspect -> map -> simulate/fill -> validate -> recover -> review on HTML."""
        self.state = FormTaskState.COMMAND_RECEIVED
        if self._check_stop():
            return self.state, FormReviewSummary(state=self.state, page_url=page_url, page_title=page_title), []

        self.state = FormTaskState.INSPECTING_WEBPAGE
        if PageInspector.has_captcha(html):
            cap_err = ErrorDetector.classify("CAPTCHA verification detected on page")
            summary = FormReviewSummary(
                state=FormTaskState.WAITING_FOR_USER_REVIEW,
                page_url=page_url,
                page_title=page_title,
                errors=[cap_err],
            )
            self.state = FormTaskState.WAITING_FOR_USER_REVIEW
            return self.state, summary, []

        fields = FormDetector.detect_fields(html)
        if self._check_stop():
            return self.state, FormReviewSummary(state=self.state, page_url=page_url, page_title=page_title), []

        self.state = FormTaskState.MAPPING_FORM_FIELDS
        mappings = FieldMapper.map_fields(fields, profile, only_missing=only_missing, include_cover_note=include_cover_note)

        self.state = FormTaskState.EXECUTING_AUTOMATION
        self.filled_history.clear()
        self.current_values = {f.field_id: f.current_value for f in fields}
        resume_filename = ""
        resume_status = "Not uploaded"
        missing: list[str] = []

        for m in mappings:
            if self._check_stop():
                return self.state, FormReviewSummary(state=self.state, page_url=page_url, page_title=page_title), mappings
            if m.action in ("blocked_submit", "blocked_consent", "skip"):
                continue
            if m.action == "ask_user":
                missing.append(m.label)
                continue
            if m.action in ("fill", "select"):
                self.filled_history[m.field_id] = self.current_values.get(m.field_id, "")
                self.current_values[m.field_id] = m.proposed_value or ""
            elif m.action == "upload" and m.proposed_value:
                self.filled_history[m.field_id] = ""
                resume_filename = Path(m.proposed_value).name
                resume_status = "Verified ready for review"
                self.current_values[m.field_id] = resume_filename

        self.state = FormTaskState.VALIDATING_FIELDS
        errors = ValidationEngine.validate_fields(fields, self.current_values)
        for alert in PageInspector.detect_page_alerts(html):
            errors.append(ErrorDetector.classify(alert))

        if errors:
            self.state = FormTaskState.ERROR_RECOVERY
            remaining: list[FormErrorItem] = []
            for err in errors:
                if err.auto_fixable and err.field_id:
                    fixed, new_val, _ = ErrorRecoveryEngine.attempt_safe_fix(err, self.current_values.get(err.field_id, ""), profile)
                    if fixed and new_val is not None:
                        self.current_values[err.field_id] = new_val
                        continue
                remaining.append(err)
            errors = remaining

        self.state = FormTaskState.FINAL_VERIFICATION
        entries: list[ReviewEntry] = []
        field_by_id = {f.field_id: f for f in fields}
        err_field_ids = {e.field_id for e in errors if e.field_id}
        for m in mappings:
            f = field_by_id.get(m.field_id)
            if f is None or f.hidden or f.disabled or f.is_submit_button:
                continue
            val = self.current_values.get(m.field_id, "")
            sec = _SECTION_MAP.get(m.canonical_key or "", "OTHER")
            if m.action == "blocked_consent":
                status = ReviewStatus.NEEDS_ATTENTION
            elif m.field_id in err_field_ids or (m.action == "ask_user" and f.required):
                status = ReviewStatus.ERROR_OR_MISSING
            elif m.action in ("fill", "select", "upload") and val:
                status = ReviewStatus.VERIFIED
            elif m.action == "ask_user":
                status = ReviewStatus.NEEDS_ATTENTION
            else:
                status = ReviewStatus.NOT_APPLICABLE
            entries.append(
                ReviewEntry(
                    section=sec,  # type: ignore[arg-type]
                    field_id=m.field_id,
                    label=m.label,
                    value=val,
                    origin=m.origin,
                    status=status,
                    note=m.reason,
                )
            )

        self.state = FormTaskState.WAITING_FOR_MISSING_INFORMATION if missing else FormTaskState.WAITING_FOR_USER_REVIEW
        summary = FormReviewSummary(
            page_url=page_url,
            page_title=page_title,
            state=self.state,
            entries=entries,
            missing_fields=missing,
            errors=errors,
            resume_filename=resume_filename,
            resume_status=resume_status,
            submission_blocked=True,
        )
        return self.state, summary, mappings

    def clear_filled(self) -> dict[str, str]:
        """Restore every field touched by automation back to its prior value."""
        restored: dict[str, str] = {}
        for field_id, prev_val in self.filled_history.items():
            self.current_values[field_id] = prev_val
            restored[field_id] = prev_val
        self.filled_history.clear()
        self.state = FormTaskState.IDLE
        return restored

    def monitor_post_submission_html(self, html: str) -> tuple[FormTaskState, str]:
        """Monitor result ONLY after user manually clicks Submit."""
        self.state = FormTaskState.MONITORING_RESULT
        outcome, detail = PageInspector.detect_submission_outcome(html)
        if outcome == "SUCCESS":
            self.state = FormTaskState.SUCCESS
        elif outcome == "FAILURE":
            self.state = FormTaskState.FAILURE
        else:
            self.state = FormTaskState.PENDING
        return self.state, detail

    def run_on_playwright_page(
        self,
        page,
        profile: UserProfile,
        only_missing: bool = False,
        scan_only: bool = False,
    ) -> tuple[FormTaskState, FormReviewSummary, list[FieldMapping]]:
        """Inspect and optionally fill/upload on a live Playwright Page (never clicks Submit)."""
        html = page.content()
        url = page.url or ""
        title = page.title() or ""
        state, summary, mappings = self.run_on_html(
            html,
            profile,
            page_url=url,
            page_title=title,
            only_missing=only_missing,
        )
        if scan_only or state == FormTaskState.CANCELLED:
            return state, summary, mappings

        for m in mappings:
            if self._check_stop():
                summary.state = self.state
                return self.state, summary, mappings
            if m.action in ("blocked_submit", "blocked_consent", "skip", "ask_user"):
                continue
            try:
                loc = page.locator(m.selector).first
                if m.action == "fill" and m.proposed_value is not None:
                    loc.fill(m.proposed_value, timeout=3000)
                elif m.action == "select" and m.proposed_value is not None:
                    loc.select_option(label=m.proposed_value, timeout=3000)
                elif m.action == "upload" and m.proposed_value:
                    loc.set_input_files(m.proposed_value, timeout=5000)
            except Exception as exc:
                summary.errors.append(
                    ErrorDetector.classify(str(exc), field_id=m.field_id, field_label=m.label)
                )
        return state, summary, mappings


def run_on_authorized_cdp_tab(
    profile: UserProfile,
    cdp_url: str = "http://127.0.0.1:9222",
    only_missing: bool = False,
    scan_only: bool = False,
    stop_signal: StopSignal | None = None,
) -> tuple[FormTaskState, FormReviewSummary]:
    """Connect to an explicitly authorized Chrome/Chromium CDP tab and run form automation."""
    from playwright.sync_api import sync_playwright

    engine = FormFillEngine(stop_signal=stop_signal)
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(cdp_url, timeout=3000)
        try:
            pages = [pg for ctx in browser.contexts for pg in ctx.pages if pg.url and not pg.url.startswith("devtools://")]
            if not pages:
                raise RuntimeError("No open web tab found in the authorized browser.")
            target_page = pages[-1]
            state, summary, _ = engine.run_on_playwright_page(
                target_page,
                profile,
                only_missing=only_missing,
                scan_only=scan_only,
            )
            return state, summary
        finally:
            browser.close()
