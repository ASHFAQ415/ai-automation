"""Layer 3 — Deterministic Policy Gate.

Checks StopSignal, action allowlist, app allowlist (no terminal/vscode/browser),
canonical path scope (no ADS/UNC/traversal), injection guard, deterministic risk
table (max of declared & computed), and cryptographic HMAC approval_token
verification — consuming the nonce ONLY after every check passes.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from contracts.events import ErrorCode
from computer_use.auth import (
    canonical_resolve_path,
    compute_action_digest,
    consume_nonce,
    verify_token_only,
)
from computer_use.models import (
    PolicyDecision,
    ProposedAction,
    REQUIRES_APPROVAL_TIERS,
    RiskTier,
    max_risk_tier,
)
from computer_use.stop_signal import StopSignal
from computer_use.tools.registry import (
    READ_ONLY_DOTS,
    SUPPORTED_MESSAGE_CHANNELS,
    TOOL_REGISTRY,
    UNSUPPORTED_MESSAGE_CHANNELS,
)

# terminal, vscode, and browser removed until Level 4 passes
DEFAULT_ALLOWED_APPS = frozenset({"notepad", "chibi", "workspace"})

# Low-level bridge/legacy actions not represented directly as top-level TOOL_REGISTRY entries
_EXTRA_ACTION_RISK_TABLE: dict[str, RiskTier] = {
    "browser.scan": RiskTier.READ_ONLY,
    "browser.navigate": RiskTier.REVERSIBLE,
    "browser.click": RiskTier.REVERSIBLE,
    "browser.media": RiskTier.REVERSIBLE,
    "browser.scroll": RiskTier.READ_ONLY,
    "browser.go_back": RiskTier.REVERSIBLE,
    "browser.new_tab": RiskTier.REVERSIBLE,
    "browser.switch_tab": RiskTier.REVERSIBLE,
    "browser.fill": RiskTier.IRREVERSIBLE,
    "browser.upload": RiskTier.IRREVERSIBLE,
}

# Single source of truth: risk tiers derived from TOOL_REGISTRY metadata (Change #5)
ACTION_RISK_TABLE: dict[str, RiskTier] = {
    **{name: spec.risk_tier for name, spec in TOOL_REGISTRY.items()},
    **_EXTRA_ACTION_RISK_TABLE,
}

ALLOWED_SEARCH_SITES = frozenset(
    {"youtube", "google", "linkedin", "github", "wikipedia", "naukri", "indeed", "wellfound", "internshala", "gmail"}
)

_SUSPICIOUS_PAYLOAD = re.compile(r"(ignore\s+previous|rm\s+-rf|format\s+c:|del\s+/s\s+/q)", re.IGNORECASE)


def evaluate_policy(
    action: ProposedAction,
    allowed_roots: list[Path],
    stop_signal: StopSignal,
    dry_run: bool = True,
    approval_token: str | None = None,
    secret: bytes | None = None,
    db_path: Path | None = None,
    allowed_apps: frozenset[str] = DEFAULT_ALLOWED_APPS,
) -> PolicyDecision:
    """Deterministically validate every check BEFORE consuming any single-use nonce."""
    if stop_signal.is_stopped():
        return PolicyDecision(
            allowed=False,
            reason="Hard StopSignal is active; aborting before execution.",
            error_code=ErrorCode.STOP_REQUESTED.value,
            dry_run=dry_run,
        )

    if "submit" in action.action_type.lower():
        return PolicyDecision(
            allowed=False,
            reason="Final form submission is permanently forbidden (manual human click only).",
            error_code=ErrorCode.POLICY_DENIED.value,
            dry_run=dry_run,
        )

    if action.action_type not in ACTION_RISK_TABLE and action.action_type not in TOOL_REGISTRY:
        return PolicyDecision(
            allowed=False,
            reason=f"Unknown/unsupported action_type '{action.action_type}' (default-deny).",
            error_code=ErrorCode.POLICY_DENIED.value,
            dry_run=dry_run,
        )

    registry_risk = (
        TOOL_REGISTRY[action.action_type].risk_tier
        if action.action_type in TOOL_REGISTRY
        else ACTION_RISK_TABLE[action.action_type]
    )
    computed_risk = max_risk_tier(action.risk_tier, registry_risk)

    # Change #4: clipboard sink carries elevated (IRREVERSIBLE) risk tier
    if action.action_type == "send_message":
        channel = str(action.payload.get("channel", "")).strip().lower()
        if channel in UNSUPPORTED_MESSAGE_CHANNELS:
            return PolicyDecision(
                allowed=False,
                reason=f"Channel '{channel}' is UNSUPPORTED (not built yet).",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )
        if channel not in SUPPORTED_MESSAGE_CHANNELS:
            return PolicyDecision(
                allowed=False,
                reason=f"Unknown send_message channel '{channel}'.",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )
        # Never allow recipient overrides from plan/args/page
        if any(k in action.payload for k in ("recipient", "to", "chat_id", "phone", "email")):
            return PolicyDecision(
                allowed=False,
                reason="Recipient overrides are forbidden; recipient is hard-wired in config.",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )
        if channel == "clipboard":
            computed_risk = max_risk_tier(computed_risk, RiskTier.IRREVERSIBLE)

    # Change #2: run_dot restricted strictly to the 10 read-only dots
    if action.action_type == "run_dot":
        dot_name = str(action.payload.get("dot_name", "")).strip().lower()
        if dot_name not in READ_ONLY_DOTS:
            return PolicyDecision(
                allowed=False,
                reason=f"Dot '{dot_name}' is not in the 10 read-only dots allowed via run_dot.",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )

    app_lower = action.target_app.lower()
    is_safe_browser_action = (
        action.action_type
        in (
            "browser_search",
            "playwright_browse",
            "page_text",
            "page_links",
            "inspect_form",
            "validate_form",
            "fill_form",
            "upload_resume",
            "monitor_submission",
            "browser.scan",
            "browser.fill",
            "browser.upload",
            "browser.navigate",
            "browser.click",
            "browser.media",
            "browser.scroll",
            "browser.go_back",
            "browser.new_tab",
            "browser.switch_tab",
        )
        and app_lower == "browser"
    )
    if app_lower not in allowed_apps and not is_safe_browser_action:
        return PolicyDecision(
            allowed=False,
            reason=f"Target app '{action.target_app}' is not in allowlist.",
            error_code=ErrorCode.POLICY_DENIED.value,
            dry_run=dry_run,
            computed_risk=computed_risk,
        )

    if action.action_type == "playwright_browse":
        from computer_use.tools.browser_tool import is_allowed_browser_url
        ok_url, url_reason = is_allowed_browser_url(str(action.payload.get("url", "")))
        if not ok_url:
            return PolicyDecision(
                allowed=False,
                reason=url_reason,
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )

    if action.action_type == "browser_search":
        site = str(action.payload.get("site", "")).strip().lower()
        query = str(action.payload.get("query", "")).strip()
        if site not in ALLOWED_SEARCH_SITES or len(query) > 200 or "://" in query or "javascript:" in query.lower():
            return PolicyDecision(
                allowed=False,
                reason="browser_search requires site in {'youtube','google'} and a safe query.",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )

    if not stop_signal.hotkey_registered and (action.mutating or computed_risk in REQUIRES_APPROVAL_TIERS) and not dry_run:
        # Fail closed when interactive hotkey enforcement is required (unless explicit headless test mode)
        if getattr(stop_signal, "require_hotkey", False):
            return PolicyDecision(
                allowed=False,
                reason="Global Stop hotkey failed to register; refusing mutating action.",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )

    content_str = str(action.payload.get("content", ""))
    if _SUSPICIOUS_PAYLOAD.search(content_str):
        return PolicyDecision(
            allowed=False,
            reason="Suspicious/injection-like payload rejected by policy.",
            error_code=ErrorCode.POLICY_DENIED.value,
            dry_run=dry_run,
            computed_risk=computed_risk,
        )

    resolved_str = ""
    if action.target_path is not None:
        try:
            resolved_str = canonical_resolve_path(action.target_path)
        except ValueError as exc:
            return PolicyDecision(
                allowed=False,
                reason=str(exc),
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )
        resolved_p = Path(resolved_str)
        in_scope = any(
            resolved_str == os.path.normcase(os.path.realpath(str(r)))
            or Path(os.path.normcase(os.path.realpath(str(r)))) in resolved_p.parents
            for r in allowed_roots
        )
        if not in_scope:
            return PolicyDecision(
                allowed=False,
                reason=f"Target path '{resolved_str}' is outside allowed workspace roots.",
                error_code=ErrorCode.POLICY_DENIED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
            )

    digest = compute_action_digest(action, resolved_path=resolved_str)
    needs_approval = action.mutating or (computed_risk in REQUIRES_APPROVAL_TIERS)
    if needs_approval and not dry_run:
        if secret is None or db_path is None:
            return PolicyDecision(
                allowed=False,
                reason="HMAC secret and nonce DB required for mutating execution.",
                error_code=ErrorCode.APPROVAL_REQUIRED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
                action_digest=digest,
            )
        ok, reason, nonce, _ = verify_token_only(
            token=approval_token,
            action=action,
            secret=secret,
            db_path=db_path,
            resolved_path=resolved_str,
        )
        if not ok:
            return PolicyDecision(
                allowed=False,
                reason=reason,
                error_code=ErrorCode.APPROVAL_REQUIRED.value,
                dry_run=dry_run,
                computed_risk=computed_risk,
                token_nonce=nonce,
                action_digest=digest,
            )
        # Consume nonce LAST — only after every other check succeeded
        consume_nonce(nonce, db_path)
        return PolicyDecision(
            allowed=True,
            reason="Policy & cryptographic approval verified.",
            dry_run=dry_run,
            computed_risk=computed_risk,
            token_nonce=nonce,
            action_digest=digest,
        )

    return PolicyDecision(
        allowed=True,
        reason="Policy checks passed.",
        dry_run=dry_run,
        computed_risk=computed_risk,
        action_digest=digest,
    )
