"""Natural-language AI Command Understanding Engine (IntentParser).

Always sets `submission_permission = False`. Uses fast deterministic intent
recognition with natural-language variations (no brittle exact-string requirement).
"""
from __future__ import annotations

import re

from computer_use.form_automation.models import CommandIntent

_STOP_RE = re.compile(r"\b(stop|halt|abort|cancel|freeze|kill)\b", re.IGNORECASE)
_CLEAR_RE = re.compile(r"\b(clear|reset|erase|undo)\b.*\b(field|form|filled|application|entry|entries)\b", re.IGNORECASE)
_UPLOAD_RESUME_RE = re.compile(r"\b(upload|attach)\b.*\b(resume|cv)\b", re.IGNORECASE)
_FIX_ERR_RE = re.compile(r"\b(fix|resolve|repair|correct)\b.*\b(error|validation|issue|problem|mistake)\b", re.IGNORECASE)
_EXPLAIN_BLOCK_RE = re.compile(
    r"\b(why|explain)\b.*\b(submit|cannot|can't|won't|block|error|fail|missing)\b", re.IGNORECASE
)
_CHECK_RE = re.compile(r"\b(check|verify|validate|review|audit)\b.*\b(info|information|form|application|filled|entry)\b", re.IGNORECASE)
_FILL_MISSING_RE = re.compile(r"\b(fill|complete)\b.*\b(missing|empty|blank|remaining)\b", re.IGNORECASE)
_SCAN_RE = re.compile(r"\b(scan|inspect|read|analyze|analyse)\b.*\b(page|form|website|tab|required|requirements?)\b", re.IGNORECASE)
_FILL_APP_RE = re.compile(
    r"\b(fill|apply|complete|autofill|auto-fill)\b.*\b(job|application|form|position|role|this|profile|resume|cv)\b",
    re.IGNORECASE,
)
_HELP_RE = re.compile(r"\b(help|what can you do|commands?)\b", re.IGNORECASE)


def parse_command_intent(raw_command: str) -> CommandIntent:
    """Interpret natural-language form commands into a strict CommandIntent."""
    text = (raw_command or "").strip()
    if text.lower().startswith("/form "):
        text = text[6:].strip()
    elif text.lower().startswith("/cu "):
        text = text[4:].strip()

    if _STOP_RE.search(text):
        return CommandIntent(
            intent="stop_automation",
            actions=["activate_stop_signal", "pause_active_job"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _CLEAR_RE.search(text):
        return CommandIntent(
            intent="clear_filled",
            actions=["clear_filled_fields", "verify_cleared"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _FIX_ERR_RE.search(text):
        return CommandIntent(
            intent="fix_errors",
            actions=["detect_errors", "classify_errors", "apply_safe_corrections", "validate_form", "show_review"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _EXPLAIN_BLOCK_RE.search(text):
        return CommandIntent(
            intent="explain_blockers",
            actions=["inspect_form", "detect_errors", "explain_blockers"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _FILL_MISSING_RE.search(text):
        return CommandIntent(
            intent="fill_missing",
            actions=["inspect_form", "map_fields", "identify_missing_information", "fill_missing_fields", "validate_form", "show_review"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _FILL_APP_RE.search(text):
        return CommandIntent(
            intent="fill_job_application",
            actions=[
                "inspect_form",
                "map_fields",
                "identify_missing_information",
                "fill_fields",
                "upload_resume",
                "validate_form",
                "show_review",
            ],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _UPLOAD_RESUME_RE.search(text):
        return CommandIntent(
            intent="upload_resume",
            actions=["inspect_form", "find_resume_field", "upload_resume", "verify_upload"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _CHECK_RE.search(text):
        return CommandIntent(
            intent="check_info",
            actions=["inspect_form", "validate_form", "show_review"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _SCAN_RE.search(text):
        return CommandIntent(
            intent="scan_page",
            actions=["inspect_form", "summarize_requirements"],
            submission_permission=False,
            raw_command=raw_command,
        )

    if _HELP_RE.search(text):
        return CommandIntent(intent="help", actions=["show_help"], submission_permission=False, raw_command=raw_command)

    return CommandIntent(intent="unknown", actions=[], submission_permission=False, raw_command=raw_command)
