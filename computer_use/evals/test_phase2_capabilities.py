"""Phase 2: Capability contract tests (registry metadata, zero-edit extensibility, Dot wrappers)."""
from __future__ import annotations

from pathlib import Path

from computer_use.tools.registry import TOOL_REGISTRY, render_capability_manifest


def test_every_registered_tool_declares_full_contract():
    """Every tool in TOOL_REGISTRY must declare output_schema, verify, undo, timeout, and test_ref."""
    assert len(TOOL_REGISTRY) >= 17
    for name, spec in TOOL_REGISTRY.items():
        assert hasattr(spec, "output_schema") and spec.output_schema is not None, f"{name} missing output_schema"
        assert getattr(spec, "verify_description", "").strip(), f"{name} missing verify_description"
        assert getattr(spec, "undo_strategy", "").strip(), f"{name} missing undo_strategy"
        assert getattr(spec, "timeout_s", 0) > 0, f"{name} missing positive timeout_s"
        assert getattr(spec, "test_ref", "").strip(), f"{name} missing test_ref"
        assert isinstance(getattr(spec, "mutating", None), bool), f"{name} missing bool mutating"


def test_capability_manifest_surfaces_contract_metadata():
    manifest = render_capability_manifest()
    assert "timeout=" in manifest
    assert "undo=" in manifest
    assert "verify=" in manifest


def test_dynamic_capability_runs_and_verifies_without_planner_or_executor_edits(tmp_path: Path):
    """Registering a brand-new ToolSpec with handler + verify_fn works end-to-end."""
    from pydantic import BaseModel, ConfigDict

    from computer_use.models import RiskTier
    from computer_use.plan_executor import GeneralPlan, GeneralPlanExecutor, PlanStep
    from computer_use.planner import build_general_planner_prompt
    from computer_use.stop_signal import StopSignal
    from computer_use.tools.registry import TextOutput, ToolSpec, ToolTier, register_tool

    class _DummyArgs(BaseModel):
        model_config = ConfigDict(extra="forbid")
        phrase: str

    tool_name = "test_phase2_upper"
    register_tool(
        ToolSpec(
            name=tool_name,
            tier=ToolTier.T0_READ_ONLY,
            risk_tier=RiskTier.READ_ONLY,
            description="Uppercase a phrase (test capability).",
            schema_cls=_DummyArgs,
            output_schema=TextOutput,
            verify_description="Output must equal phrase.upper().",
            verify_fn=lambda args, out: (
                str(out) == str(args.get("phrase", "")).upper(),
                "Uppercased output mismatch.",
            ),
            undo_strategy="none (read-only)",
            timeout_s=5.0,
            test_ref="computer_use/evals/test_phase2_capabilities.py",
            mutating=False,
            handler=lambda args: str(args.get("phrase", "")).upper(),
        )
    )
    try:
        prompt = build_general_planner_prompt("uppercase hello")
        assert tool_name in prompt, "Planner manifest must discover newly registered capability"

        ex = GeneralPlanExecutor(
            db_path=tmp_path / "state.sqlite",
            allowed_roots=[tmp_path],
            stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        )
        res = ex.execute(
            task_id="p2b-ok",
            plan=GeneralPlan(
                raw_command="uppercase hello",
                steps=[PlanStep(id="s1", tool=tool_name, args={"phrase": "hello"})],
            ),
        )
        assert res.final_status == "SUCCEEDED", f"Expected SUCCEEDED, got {res.final_status}: {res.summary}"
        assert res.outputs.get("s1") == "HELLO"

        # Now prove verify_fn failure marks the step FAILED (never lies ok).
        TOOL_REGISTRY[tool_name] = TOOL_REGISTRY[tool_name].model_copy(
            update={"handler": lambda _args: "WRONG"}
        )
        res_bad = ex.execute(
            task_id="p2b-bad",
            plan=GeneralPlan(
                raw_command="uppercase hello",
                steps=[PlanStep(id="s1", tool=tool_name, args={"phrase": "hello"})],
            ),
        )
        assert res_bad.final_status != "SUCCEEDED"
        assert "mismatch" in (res_bad.step_records[0].detail or "").lower()
    finally:
        TOOL_REGISTRY.pop(tool_name, None)


def test_readonly_dot_capability_wrappers_and_write_dot_rejection():
    import pytest
    from computer_use.tools.registry import (
        READ_ONLY_DOTS,
        ToolTier,
        build_readonly_dot_capability,
        register_readonly_dot_capabilities,
    )

    assert len(READ_ONLY_DOTS) == 10
    for forbidden in ("build", "github_dev", "deploy", "nonexistent"):
        with pytest.raises(ValueError):
            build_readonly_dot_capability(forbidden)

    created: list[str] = []
    try:
        created = register_readonly_dot_capabilities()
        assert len(created) == 10
        for dot_name in READ_ONLY_DOTS:
            cap_name = f"dot.{dot_name}"
            assert cap_name in TOOL_REGISTRY
            spec = TOOL_REGISTRY[cap_name]
            assert spec.tier == ToolTier.T0_READ_ONLY
            assert spec.mutating is False
            assert spec.timeout_s > 0
            assert "read-only" in spec.undo_strategy.lower()
            assert spec.verify_description.strip()
            assert spec.test_ref.strip()
    finally:
        for cap_name in created:
            TOOL_REGISTRY.pop(cap_name, None)


