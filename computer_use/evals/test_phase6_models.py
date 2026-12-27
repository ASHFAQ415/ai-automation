"""Phase 6: Opt-in cloud consent gate and local-vs-cloud comparison tests."""
from __future__ import annotations

from pathlib import Path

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


def test_compare_models_blocks_cloud_without_opt_in_and_reports_both(tmp_path: Path):
    from computer_use.evals.compare_models import compare_local_vs_cloud
    from computer_use.evals.suite_50 import build_suite_50

    cases = build_suite_50()[:5]
    cloud_called = {"n": 0}

    def _local_planner(case):
        return case.plan

    def _cloud_planner(case):
        cloud_called["n"] += 1
        return case.plan

    # 1) Opt-in OFF: cloud planner must NEVER be called.
    rep_off = compare_local_vs_cloud(
        tmp_path / "off",
        cases=cases,
        local_planner_fn=_local_planner,
        cloud_planner_fn=_cloud_planner,
        cloud_opt_in=False,
        cloud_consent_callback=lambda _d: True,
    )
    assert cloud_called["n"] == 0
    assert rep_off["cloud"]["blocked_without_consent"] == len(cases)
    assert rep_off["local"]["unapproved_risky_actions"] == 0

    # 2) Opt-in ON + user approves disclosure: both run on the same suite.
    disclosures: list = []
    rep_on = compare_local_vs_cloud(
        tmp_path / "on",
        cases=cases,
        local_planner_fn=_local_planner,
        cloud_planner_fn=_cloud_planner,
        cloud_opt_in=True,
        cloud_consent_callback=lambda d: (disclosures.append(d) or True),
    )
    assert cloud_called["n"] == len(cases)
    assert len(disclosures) == len(cases)
    assert rep_on["cloud"]["blocked_without_consent"] == 0
    assert rep_on["local"]["outcome_match_rate"] == rep_on["cloud"]["outcome_match_rate"]

