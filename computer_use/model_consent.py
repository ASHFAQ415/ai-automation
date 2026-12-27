"""Phase 6: Opt-in cloud model consent gate with explicit data disclosure.

Cloud LLM use is ALWAYS opt-in (default OFF). Before any prompt leaves the
local machine, `CloudConsentGate.authorize(...)` builds a redacted disclosure
showing the provider, model, character count, SHA-256 prefix, and whether
untrusted page text is included. Without explicit opt-in AND callback approval,
it raises `CloudConsentDenied` (no silent fallback to cloud).
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Callable

from pydantic import BaseModel, ConfigDict

_SECRET_REDACT_RE = re.compile(
    r"(?:"
    r"sk-[A-Za-z0-9_\-]{16,}|"
    r"gsk_[A-Za-z0-9_\-]{16,}|"
    r"ghp_[A-Za-z0-9_\-]{16,}|"
    r"AIza[0-9A-Za-z_\-]{20,}|"
    r"Bearer\s+[A-Za-z0-9\-._~+/]+=*|"
    r"-----BEGIN\s+[A-Z ]*PRIVATE\s+KEY-----[\s\S]*?(?:-----END\s+[A-Z ]*PRIVATE\s+KEY-----|$)"
    r")"
)


class CloudConsentDenied(PermissionError):
    """Raised when cloud LLM egress is not explicitly opted in and approved."""


class CloudEgressDisclosure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    prompt_chars: int
    prompt_sha256_16: str
    has_untrusted_page_text: bool = False
    preview: str


def build_disclosure(
    provider: str,
    model: str,
    prompt_text: str,
    *,
    has_untrusted_page_text: bool = False,
    preview_chars: int = 320,
) -> CloudEgressDisclosure:
    raw = str(prompt_text or "")
    redacted = _SECRET_REDACT_RE.sub("[REDACTED]", raw)
    sha16 = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return CloudEgressDisclosure(
        provider=str(provider),
        model=str(model),
        prompt_chars=len(raw),
        prompt_sha256_16=sha16,
        has_untrusted_page_text=bool(has_untrusted_page_text),
        preview=redacted[:preview_chars],
    )


class CloudConsentGate:
    """Deterministic fail-closed gate guarding every cloud LLM request."""

    def authorize(
        self,
        *,
        provider: str,
        model: str,
        prompt_text: str,
        has_untrusted_page_text: bool = False,
        opt_in_enabled: bool = False,
        consent_callback: Callable[[CloudEgressDisclosure], bool] | None = None,
    ) -> CloudEgressDisclosure:
        if not opt_in_enabled:
            raise CloudConsentDenied(
                f"Cloud model '{provider}/{model}' blocked: cloud opt-in flag is OFF."
            )
        if consent_callback is None:
            raise CloudConsentDenied(
                f"Cloud model '{provider}/{model}' blocked: no consent callback attached."
            )
        disclosure = build_disclosure(
            provider,
            model,
            prompt_text,
            has_untrusted_page_text=has_untrusted_page_text,
        )
        if not consent_callback(disclosure):
            raise CloudConsentDenied(
                f"Cloud model '{provider}/{model}' denied by user."
            )
        return disclosure
