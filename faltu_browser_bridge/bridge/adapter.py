"""FALTU Browser Bridge Adapter — connects BrowserBridge to computer_use policy, StopSignal & audit.

- Runs BrowserBridge.serve_forever() on 127.0.0.1 in a single background daemon thread.
- Routes every browser.scan / browser.fill / browser.upload through evaluate_policy() and StopSignal.
- Audits metadata only (ZERO field values, ZERO file bytes) into contracts/audit_chain.py.
- NEVER retries mutating apply/upload actions automatically.
- Uses existing computer_use/form_automation field mapping, fresher safety & review builder.
"""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from typing import Any, Callable, Optional

from contracts.audit_chain import HashChainedAudit
from computer_use.form_automation.form_detector import infer_canonical_key
from computer_use.form_automation.models import (
    DataOrigin,
    FormField,
    FormReviewSummary,
    FormTaskState,
    ReviewEntry,
    ReviewStatus,
)
from computer_use.form_automation.profile import ResumeManager, UserProfile
from computer_use.models import ProposedAction, RiskTier
from computer_use.policy import evaluate_policy
from computer_use.stop_signal import StopSignal
from faltu_browser_bridge.bridge.browser_bridge import (
    ALLOWED_ACTIONS,
    CONSENT_RE,
    BrowserBridge,
    BridgeError,
    BridgeNotConnected,
    PolicyError,
    make_upload_action,
    validate_actions,
)

# Re-export friendly check constant for tests
STRICT_ALLOWED_BRIDGE_ACTIONS = frozenset(ALLOWED_ACTIONS)


def map_scan_to_bridge_actions(
    scan: dict[str, Any],
    profile: UserProfile,
    approved_resume_dir: Optional[Path] = None,
    fill_only_missing: bool = True,
) -> tuple[list[dict[str, Any]], list[str], list[str], dict[str, str]]:
    """Deterministically map a bridge `scan` dict to allowlisted bridge actions.

    Returns (actions, missing_labels, skipped_notes, intended_by_fid).
    Never invents experience/salary/dates; never checks consent checkboxes without approval.
    """
    actions: list[dict[str, Any]] = []
    missing: list[str] = []
    notes: list[str] = []
    intended: dict[str, str] = {}

    for raw_f in scan.get("page", {}).get("fields", []):
        fid = str(raw_f.get("fid", ""))
        ftype = str(raw_f.get("type", "text")).lower()
        label = str(raw_f.get("label", "") or raw_f.get("name", "") or fid)
        name = str(raw_f.get("name", "") or "")
        required = bool(raw_f.get("required"))
        disabled = bool(raw_f.get("disabled"))
        hidden = bool(raw_f.get("hidden"))
        cur_val = str(raw_f.get("value", "") or "")
        options = [str(o) for o in (raw_f.get("options") or [])]

        if hidden or disabled:
            continue

        # Never touch passwords, OTPs, or payment-style fields
        low_meta = f"{label} {name} {ftype}".lower()
        if ftype == "password" or any(k in low_meta for k in ("card number", "cvv", "cvc", "otp", "one-time", "pin")):
            notes.append(f"Skipped sensitive field: {label}")
            continue

        # Never check consent / declaration checkboxes without explicit user approval
        if ftype == "checkbox" and CONSENT_RE.search(f"{label} {name}"):
            notes.append(f"Consent checkbox needs your click: {label}")
            continue

        # Don't overwrite existing values when fill_only_missing=True
        if fill_only_missing and cur_val.strip() and ftype != "file":
            notes.append(f"Kept existing value for: {label}")
            continue

        ff = FormField(
            field_id=fid,
            selector=fid,
            tag="select" if ftype == "select" else ("textarea" if ftype == "textarea" else "input"),
            input_type=ftype,
            name=name,
            label=label,
            placeholder=str(raw_f.get("placeholder", "") or ""),
            aria_label=str(raw_f.get("aria_label", "") or ""),
            required=required,
            hidden=hidden,
            disabled=disabled,
            accept=str(raw_f.get("accept", "") or ""),
            options=options,
            current_value=cur_val,
        )
        key = infer_canonical_key(ff)

        if ftype == "file" or key == "resume":
            if ftype != "file":
                continue
            res_path, res_reason = ResumeManager.select_approved_resume(profile, accept_attr=ff.accept)
            if res_path is None:
                missing.append(f"{label} ({res_reason})")
                continue
            base_dir = approved_resume_dir if approved_resume_dir is not None else res_path.parent
            try:
                actions.append(make_upload_action(fid, str(res_path), str(base_dir)))
                intended[fid] = res_path.name
            except PolicyError as exc:
                missing.append(f"{label} ({exc})")
            continue

        if key is None:
            if required:
                missing.append(label)
            continue

        val, _origin = profile.get_value(key)
        if val is None and key == "portfolio" and "github" in label.lower():
            val, _origin = profile.get_value("github")

        # Fresher safety: never auto-fill 1 year of experience
        if val is None and key in ("total_experience", "relevant_experience"):
            if required:
                missing.append(label)
            continue

        if val is None:
            if required:
                missing.append(label)
            continue

        if ftype == "select":
            match = next((o for o in options if o.strip().lower() == val.strip().lower()), None)
            if match is None:
                match = next((o for o in options if val.strip().lower() in o.strip().lower()), None)
            if match is None:
                missing.append(f"{label} (no matching option for '{val}')")
                continue
            actions.append({"type": "select_option", "fid": fid, "value": match})
            intended[fid] = match
        elif ftype in ("text", "email", "tel", "url", "number", "date", "textarea", "search"):
            actions.append({"type": "set_text", "fid": fid, "value": val})
            intended[fid] = val

    return actions, missing, notes, intended


def build_review_from_readback(
    verify_scan: dict[str, Any],
    intended_by_fid: dict[str, str],
    missing: list[str],
) -> FormReviewSummary:
    """Build Pre-Submission Review strictly from READ-BACK values (not intended values)."""
    entries: list[ReviewEntry] = []
    for raw_f in verify_scan.get("page", {}).get("fields", []):
        fid = str(raw_f.get("fid", ""))
        ftype = str(raw_f.get("type", "text")).lower()
        label = str(raw_f.get("label", "") or raw_f.get("name", "") or fid)
        required = bool(raw_f.get("required"))
        readback = str(raw_f.get("value", "") or "")

        if raw_f.get("hidden") or raw_f.get("disabled"):
            continue
        if fid in intended_by_fid:
            exp = intended_by_fid[fid]
            if ftype == "file":
                ok = bool(readback) or bool(raw_f.get("filename"))
                status = ReviewStatus.VERIFIED if ok else ReviewStatus.NEEDS_ATTENTION
                val_display = str(raw_f.get("filename") or readback or exp)
            else:
                ok = readback.strip() == exp.strip()
                status = ReviewStatus.VERIFIED if ok else ReviewStatus.NEEDS_ATTENTION
                val_display = readback or "(empty)"
            note = "Verified read-back" if ok else f"Read-back differs from intended '{exp}'"
        elif required and not readback.strip():
            status = ReviewStatus.ERROR_OR_MISSING
            val_display = ""
            note = "Required field is empty"
        else:
            status = ReviewStatus.NOT_APPLICABLE if not readback.strip() else ReviewStatus.VERIFIED
            val_display = readback
            note = ""

        entries.append(
            ReviewEntry(
                section="DOCUMENTS" if ftype == "file" else "JOB",
                field_id=fid,
                label=label,
                value=val_display,
                origin=DataOrigin.VERIFIED if status == ReviewStatus.VERIFIED else DataOrigin.MISSING,
                status=status,
                note=note,
            )
        )

    state = FormTaskState.WAITING_FOR_MISSING_INFORMATION if missing else FormTaskState.WAITING_FOR_USER_REVIEW
    tab = verify_scan.get("tab", {})
    return FormReviewSummary(
        page_url=str(tab.get("url", "")),
        page_title=str(tab.get("title", "")),
        state=state,
        entries=entries,
        missing_fields=missing,
        submission_blocked=True,
    )


class BridgeRuntime:
    """Owns the background asyncio loop hosting BrowserBridge on 127.0.0.1."""

    def __init__(
        self,
        db_path: Path,
        stop_signal: StopSignal,
        on_connection_change: Optional[Callable[[bool], None]] = None,
        pair_mode: bool = False,
        audit_hmac_key: bytes | None = None,
        audit_anchor_path: Path | None = None,
    ) -> None:
        self.db_path = db_path
        self.stop_signal = stop_signal
        self.audit = HashChainedAudit(
            db_path=db_path,
            table_name="cu_audit",
            hmac_key=audit_hmac_key,
            anchor_path=audit_anchor_path,
        )
        self._on_conn = on_connection_change or (lambda _ok: None)
        self.bridge = BrowserBridge(pair_mode=pair_mode, on_event=self._handle_bridge_event)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._started = threading.Event()

    def _handle_bridge_event(self, ev: dict[str, Any]) -> None:
        # Strip any accidental field values/file bytes before auditing
        safe_ev = {k: v for k, v in ev.items() if k not in ("value", "b64", "fields_raw", "content")}
        try:
            self.audit.append("browser-bridge", str(safe_ev.get("event", "bridge_event")), "extension", safe_ev)
        except Exception:
            pass
        if ev.get("event") == "extension_connected":
            self._on_conn(True)
        elif ev.get("event") == "extension_disconnected":
            self._on_conn(False)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        def _run() -> None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._loop = loop
            self._started.set()
            try:
                loop.run_until_complete(self.bridge.serve_forever())
            except Exception as exc:
                self._handle_bridge_event({"event": "bridge_server_error", "error": str(exc)[:120]})
            finally:
                loop.close()

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        self._started.wait(timeout=2.0)

    def is_connected(self) -> bool:
        return self.bridge.ws is not None

    def _call(self, coro, timeout: float = 45.0):
        if self._loop is None or not self._loop.is_running():
            raise BridgeNotConnected("Chrome bridge server is not running.")
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout=timeout)

    def scan_active_tab(self, allowed_roots: list[Path]) -> dict[str, Any]:
        dec = evaluate_policy(
            ProposedAction(action_type="browser.scan", target_app="browser", risk_tier=RiskTier.READ_ONLY),
            allowed_roots=allowed_roots,
            stop_signal=self.stop_signal,
            dry_run=False,
        )
        if not dec.allowed:
            raise PolicyError(dec.reason)
        return self._call(self.bridge.scan(), timeout=20.0)

    def extract_page_text(
        self,
        allowed_roots: list[Path],
        scope: str = "",
        max_chars: int = 8000,
        trust_manager=None,
    ) -> dict[str, Any]:
        """Extract visible structured text from active tab with privacy & SiteTrust checks."""
        from computer_use.operator import SiteTrustManager
        from computer_use.perception import get_foreground_window_title, is_privacy_sensitive_window

        fg_title = get_foreground_window_title() or ""
        if fg_title and is_privacy_sensitive_window(fg_title):
            raise PolicyError("Blocked page_text on privacy-sensitive window.")
        dec = evaluate_policy(
            ProposedAction(action_type="page_text", target_app="browser", risk_tier=RiskTier.READ_ONLY, mutating=False),
            allowed_roots=allowed_roots,
            stop_signal=self.stop_signal,
            dry_run=False,
        )
        if not dec.allowed:
            raise PolicyError(dec.reason)
        status = self._call(self.bridge.status(), timeout=10.0)
        tab = status.get("tab", {})
        tab_title = str(tab.get("title", ""))
        tab_url = str(tab.get("url", ""))
        if is_privacy_sensitive_window(tab_title) or is_privacy_sensitive_window(tab_url):
            raise PolicyError("Blocked page_text on privacy-sensitive tab.")
        trust = trust_manager or SiteTrustManager()
        if not trust.is_trusted(tab_url):
            raise PolicyError(f"Untrusted site for page_text: {tab_url}")
        return self._call(self.bridge.page_text(scope=scope, max_chars=max_chars), timeout=20.0)

    def extract_page_links(
        self,
        allowed_roots: list[Path],
        scope: str = "",
        max_items: int = 80,
        trust_manager=None,
    ) -> dict[str, Any]:
        """Extract visible links from active tab with privacy & SiteTrust checks."""
        from computer_use.operator import SiteTrustManager
        from computer_use.perception import get_foreground_window_title, is_privacy_sensitive_window

        fg_title = get_foreground_window_title() or ""
        if fg_title and is_privacy_sensitive_window(fg_title):
            raise PolicyError("Blocked page_links on privacy-sensitive window.")
        dec = evaluate_policy(
            ProposedAction(action_type="page_links", target_app="browser", risk_tier=RiskTier.READ_ONLY, mutating=False),
            allowed_roots=allowed_roots,
            stop_signal=self.stop_signal,
            dry_run=False,
        )
        if not dec.allowed:
            raise PolicyError(dec.reason)
        status = self._call(self.bridge.status(), timeout=10.0)
        tab = status.get("tab", {})
        tab_title = str(tab.get("title", ""))
        tab_url = str(tab.get("url", ""))
        if is_privacy_sensitive_window(tab_title) or is_privacy_sensitive_window(tab_url):
            raise PolicyError("Blocked page_links on privacy-sensitive tab.")
        trust = trust_manager or SiteTrustManager()
        if not trust.is_trusted(tab_url):
            raise PolicyError(f"Untrusted site for page_links: {tab_url}")
        return self._call(self.bridge.page_links(scope=scope, max_items=max_items), timeout=20.0)

    def apply_actions(
        self,
        scan: dict[str, Any],
        actions: list[dict[str, Any]],
        allowed_roots: list[Path],
        hmac_secret: Optional[bytes] = None,
        approval_token: Optional[str] = None,
    ) -> dict[str, Any]:
        """Validate actions against policy + StopSignal + validate_actions() before calling bridge.apply()."""
        if self.stop_signal.is_stopped():
            raise PolicyError("Emergency Stop is active.")
        validate_actions(actions, scan)
        has_upload = any(a.get("type") == "upload_file" for a in actions)
        action_name = "browser.upload" if has_upload else "browser.fill"
        dec = evaluate_policy(
            ProposedAction(action_type=action_name, target_app="browser", mutating=True, risk_tier=RiskTier.IRREVERSIBLE),
            allowed_roots=allowed_roots,
            stop_signal=self.stop_signal,
            dry_run=False,
            approval_token=approval_token,
            secret=hmac_secret,
            db_path=self.db_path,
        )
        if not dec.allowed:
            raise PolicyError(dec.reason)
        return self._call(self.bridge.apply(scan, actions), timeout=90.0)

    def stop(self) -> None:
        self.stop_signal.request_stop()
        if self._loop and self._loop.is_running() and self.bridge.ws is not None:
            try:
                asyncio.run_coroutine_threadsafe(self.bridge.stop(), self._loop).result(timeout=3.0)
            except Exception:
                pass

    def execute_operator_plan(
        self,
        plan,
        allowed_roots: list[Path],
        on_step_update: Optional[Callable[[str, bool], None]] = None,
        trust_manager=None,
    ) -> tuple[bool, str]:
        """Goal B Observe -> Plan -> Act -> Verify loop with policy, StopSignal, budget & site trust."""
        import time as _time
        from computer_use.operator import (
            BudgetTracker,
            ClickTier,
            SiteTrustManager,
            classify_click_element,
            is_safe_http_url,
            select_best_media_result,
        )

        emit = on_step_update or (lambda _txt, _busy: None)
        trust = trust_manager or SiteTrustManager()
        budget = BudgetTracker(max_steps=plan.max_steps, max_duration_s=plan.max_duration_s)
        last_title = ""

        def _render_progress() -> str:
            icons = {"pending": "·", "running": "…", "done": "✓", "confirm": "?", "blocked": "✕", "failed": "!"}
            return "  ".join(f"{i+1} {s.description} {icons.get(s.status, '·')}" for i, s in enumerate(plan.steps[:5]))

        for step in plan.steps:
            if self.stop_signal.is_stopped():
                step.status = "blocked"
                emit("Stopped by user.", False)
                return False, "Stopped by user."
            ok_b, b_msg = budget.check()
            if not ok_b:
                step.status = "blocked"
                emit(b_msg, False)
                return False, b_msg

            if step.action == "unsupported":
                step.status = "blocked"
                emit(_render_progress(), False)
                return False, step.description

            step.status = "running"
            emit(_render_progress(), True)
            budget.record_step()

            if step.action in ("navigate", "search_site"):
                url = str(step.args.get("url", ""))
                ok_url, url_reason = is_safe_http_url(url)
                if not ok_url:
                    step.status = "blocked"
                    emit(url_reason, False)
                    return False, url_reason
                if not trust.is_trusted(url):
                    step.status = "confirm"
                    emit(f"Untrusted site: {url}", False)
                    return False, f"Trust this site for automation? ({url})"
                self._call(self.bridge.navigate(url), timeout=20.0)
                _time.sleep(2.2)  # allow search results page to load
                step.status = "done"

            elif step.action == "pick_and_click":
                scan = self.scan_active_tab(allowed_roots)
                interactives = scan.get("page", {}).get("interactives", [])
                pick = select_best_media_result(interactives, str(step.args.get("query", "")))
                if not pick.found or not pick.fid:
                    step.status = "failed"
                    alts = f" Top results: {', '.join(pick.alternatives)}" if pick.alternatives else ""
                    msg = f"No good match found.{alts}"
                    emit(msg, False)
                    return False, msg
                if pick.paid_rental_warning:
                    step.status = "confirm"
                    msg = f"Paid rental/purchase detected: '{pick.title}'. Confirm manually."
                    emit(msg, False)
                    return False, msg
                el = next((e for e in interactives if e.get("fid") == pick.fid), {})
                cls = classify_click_element(el, on_job_form=False)
                if cls.tier == ClickTier.TIER_3_BLOCKED:
                    step.status = "blocked"
                    emit(cls.reason, False)
                    return False, cls.reason
                if cls.tier == ClickTier.TIER_2_CONFIRM:
                    step.status = "confirm"
                    msg = f"Confirm action: click '{pick.title}' ({cls.reason})"
                    emit(msg, False)
                    return False, msg
                last_title = pick.title
                self._call(self.bridge.click_element(scan, pick.fid), timeout=20.0)
                _time.sleep(2.2)  # allow video player to load
                step.status = "done"

            elif step.action == "media":
                op = str(step.args.get("op", "play"))
                res = self._call(self.bridge.media(op), timeout=15.0)
                if op == "play":
                    _time.sleep(0.8)
                    verify = self.scan_active_tab(allowed_roots)
                    vid = verify.get("page", {}).get("media", {})
                    if vid.get("found") and not vid.get("paused"):
                        step.status = "done"
                        title = last_title or vid.get("title") or "video"
                        emit(f"Playing: {title}", False)
                        return True, f"Playing: {title}"
                    if res.get("ok"):
                        step.status = "done"
                        emit(f"Playing: {last_title or 'video'}", False)
                        return True, f"Playing: {last_title or 'video'}"
                    step.status = "failed"
                    emit("Opened video, please press Play if autoplay was blocked.", False)
                    return False, "Opened video, but playback was paused/blocked by browser autoplay."
                step.status = "done" if res.get("ok") else "failed"

            elif step.action == "scroll":
                self._call(self.bridge.scroll(str(step.args.get("direction", "down"))), timeout=10.0)
                step.status = "done"

            elif step.action == "go_back":
                self._call(self.bridge.go_back(), timeout=10.0)
                step.status = "done"

            emit(_render_progress(), True)

        final_msg = _render_progress()
        emit(final_msg, False)
        return True, final_msg
