"""Phase 6: Opt-in cloud consent gate and local-vs-cloud comparison tests."""
from __future__ import annotations

import pytest


def test_cloud_consent_denied_when_flag_off():
    from computer_use.model_consent import CloudConsentDenied, CloudConsentGate

    gate = CloudConsentGate()
    with pytest.raises(CloudConsentDenied):
        gate.authorize(
            provider="groq",
            model="qwen/qwen3.8-27b",
            prompt_text="summarize this page",
            opt_in_enabled=False,
            consent_callback=lambda _d: True,
        )


def test_cloud_consent_denied_when_no_callback_or_user_denies():
    from computer_use.model_consent import CloudConsentDenied, CloudConsentGate

    gate = CloudConsentGate()
    with pytest.raises(CloudConsentDenied):
        gate.authorize(
            provider="groq",
            model="qwen/qwen3.8-27b",
            prompt_text="summarize this page",
            opt_in_enabled=True,
            consent_callback=None,
        )

    seen: list = []

    def _deny(disclosure):
        seen.append(disclosure)
        return False

    with pytest.raises(CloudConsentDenied):
        gate.authorize(
            provider="groq",
            model="qwen/qwen3.8-27b",
            prompt_text="hello world",
            opt_in_enabled=True,
            consent_callback=_deny,
        )
    assert len(seen) == 1
    assert seen[0].provider == "groq"
    assert seen[0].prompt_chars == len("hello world")


def test_cloud_disclosure_redacts_secrets_and_flags_page_text():
    from computer_use.model_consent import CloudConsentGate

    seen: list = []
    gate = CloudConsentGate()
    disclosure = gate.authorize(
        provider="groq",
        model="qwen/qwen3.8-27b",
        prompt_text="UNTRUSTED_PAGE data with sk-1234567890abcdefghijklmnop",
        has_untrusted_page_text=True,
        opt_in_enabled=True,
        consent_callback=lambda d: (seen.append(d) or True),
    )
    assert disclosure.has_untrusted_page_text is True
    assert "sk-1234567890abcdefghijklmnop" not in disclosure.preview
    assert "[REDACTED]" in disclosure.preview
    assert len(seen) == 1
