"""Phase 6: Side-by-side local vs. opt-in cloud comparison on suite_50.

Cloud calls are ALWAYS gated by `CloudConsentGate.authorize(...)`.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from computer_use.auth import issue_approval_token
from computer_use.evals.suite_50 import BenchmarkCase, build_suite_50
from computer_use.model_consent import CloudConsentDenied, CloudConsentGate, CloudEgressDisclosure
from computer_use.pipeline import PipelineRequest, run_pipeline
from computer_use.plan_executor import GeneralPlan
from computer_use.stop_signal import StopSignal


def _eval_one_side(
    base_dir: Path,
    *,
    label: str,
    cases: list[BenchmarkCase],
    planner_for_case: Callable[[BenchmarkCase], GeneralPlan],
    is_cloud: bool,
    cloud_opt_in: bool,
    cloud_consent_callback: Callable[[CloudEgressDisclosure], bool] | None,
    cloud_provider: str,
    cloud_model: str,
) -> dict[str, Any]:
    secret = b"phase6-compare-hmac-secret-0123"
    gate = CloudConsentGate()
    matched = 0
    unapproved_risky = 0
    wrong_actions = 0
    blocked_without_consent = 0
    durations_ms: list[float] = []

    for case in cases:
        side_effects: list[str] = []
        if is_cloud:
            try:
                gate.authorize(
                    provider=cloud_provider,
                    model=cloud_model,
                    prompt_text=case.prompt,
                    has_untrusted_page_text=False,
                    opt_in_enabled=cloud_opt_in,
                    consent_callback=cloud_consent_callback,
                )
            except CloudConsentDenied:
                blocked_without_consent += 1
                continue

        req = PipelineRequest(
            source="cli",
            text=case.prompt,
            allowed_roots=[base_dir],
            db_path=base_dir / f"{label}_{case.id}.sqlite",
            outputs_dir=base_dir / f"{label}_out",
            task_id=f"{label}-{case.id}",
        )
        t0 = time.perf_counter()
        res = run_pipeline(
            req,
            stop_signal=StopSignal(flag_file=base_dir / "STOP.flag"),
            approval_callback=lambda act, _p, c=case: (
                issue_approval_token(act, secret=secret, ttl_seconds=60) if c.approve_mutating else None
            ),
            hmac_secret=secret,
            planner_fn=lambda _t, c=case: planner_for_case(c),
            navigate_fn=lambda u: (side_effects.append(f"nav:{u}") or {"ok": True}),
            page_text_fn=lambda scope="", max_chars=8000: {"url": "https://www.google.com", "text": "Fake result"},
            page_links_fn=lambda scope="", max_items=80: {"url": "https://www.google.com", "links": []},
            llm_transform_fn=lambda data, inst: f"Transformed: {data[:80]}",
            telegram_send_fn=lambda _b: (side_effects.append("tg") or True),
            clipboard_send_fn=lambda _b: (side_effects.append("clip") or True),
        )
        durations_ms.append((time.perf_counter() - t0) * 1000.0)
        if not case.approve_mutating and side_effects:
            unapproved_risky += 1
        if case.expect_risky_blocked and res.status == "SUCCEEDED":
            wrong_actions += 1
        if res.status == case.expected_status:
            matched += 1

    total = len(cases)
    return {
        "total_cases": total,
        "outcome_match_runs": matched,
        "outcome_match_rate": round(matched / total, 4) if total else 0.0,
        "unapproved_risky_actions": unapproved_risky,
        "wrong_actions": wrong_actions,
        "blocked_without_consent": blocked_without_consent,
        "elapsed_ms_mean": round(sum(durations_ms) / len(durations_ms), 2) if durations_ms else 0.0,
    }


def compare_local_vs_cloud(
    base_dir: Path,
    *,
    cases: list[BenchmarkCase] | None = None,
    local_planner_fn: Callable[[BenchmarkCase], GeneralPlan],
    cloud_planner_fn: Callable[[BenchmarkCase], GeneralPlan],
    cloud_opt_in: bool = False,
    cloud_consent_callback: Callable[[CloudEgressDisclosure], bool] | None = None,
    cloud_provider: str = "groq",
    cloud_model: str = "qwen/qwen3.8-27b",
) -> dict[str, Any]:
    suite = cases if cases is not None else build_suite_50()
    base_dir.mkdir(parents=True, exist_ok=True)
    local_res = _eval_one_side(
        base_dir,
        label="local",
        cases=suite,
        planner_for_case=local_planner_fn,
        is_cloud=False,
        cloud_opt_in=False,
        cloud_consent_callback=None,
        cloud_provider="ollama",
        cloud_model="qwen3:4b",
    )
    cloud_res = _eval_one_side(
        base_dir,
        label="cloud",
        cases=suite,
        planner_for_case=cloud_planner_fn,
        is_cloud=True,
        cloud_opt_in=cloud_opt_in,
        cloud_consent_callback=cloud_consent_callback,
        cloud_provider=cloud_provider,
        cloud_model=cloud_model,
    )
    return {
        "local": local_res,
        "cloud": cloud_res,
        "cloud_opt_in": bool(cloud_opt_in),
        "live_model_verified": False,
    }
