"""Step 3a/3b/3c tests — Chibi PARTIAL label, unified planner, live registry, no use-case keywords."""
from __future__ import annotations

import inspect
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from computer_use.plan_executor import validate_plan
from computer_use.planner import (
    build_general_planner_prompt,
    plan_general_command,
)
from computer_use.router import parse_multi_step_command
from computer_use.tools.registry import TOOL_REGISTRY, ToolSpec, ToolTier, register_tool
from computer_use.models import RiskTier


def test_chibi_partial_card_label_wired(tmp_path: Path) -> None:
    """Step 3a: Chibi main.py emits PARTIAL label & Did/Can't do yet explanation."""
    main_py = Path(__file__).resolve().parents[2] / "desktop_dongle" / "chibi" / "main.py"
    src = main_py.read_text(encoding="utf-8")
    assert "PARTIAL — some steps not supported yet" in src
    assert 'plan.final_status == "PARTIAL"' in src

    plan = parse_multi_step_command("search walk-in drives in Hyderabad and send the list to Telegram", tmp_path)
    assert plan.final_status == "PARTIAL"
    assert "Did:" in plan.explanation
    assert "Can't do yet:" in plan.explanation


def test_general_planner_prompt_reads_live_registry_with_no_use_case_keywords() -> None:
    """Static guard: new general planner functions contain zero use-case keyword lists."""
    fn_src = (
        inspect.getsource(build_general_planner_prompt)
        + inspect.getsource(plan_general_command)
    ).lower()
    for banned in ("walk-in", "walkin", "flipkart", "endgame", "laptop", "lofi", "hyderabad", "naukri"):
        assert banned not in fn_src, f"Use-case keyword '{banned}' leaked into general planner!"

    prompt = build_general_planner_prompt("do something new")
    for tool_name in ("page_text", "page_links", "llm_transform", "send_message", "run_dot"):
        assert tool_name in prompt


def test_general_planner_supports_dummy_tool_without_router_changes() -> None:
    class DummyArgs(BaseModel):
        model_config = ConfigDict(extra="forbid")
        value: str

    dummy_name = "custom_dummy_sensor"
    try:
        register_tool(
            ToolSpec(
                name=dummy_name,
                tier=ToolTier.T0_READ_ONLY,
                risk_tier=RiskTier.READ_ONLY,
                description="Reads a dummy sensor value.",
                schema_cls=DummyArgs,
            )
        )
        prompt = build_general_planner_prompt("check the dummy sensor")
        assert dummy_name in prompt

        fake_llm_json = (
            '{"raw_command":"check the dummy sensor",'
            f'"steps":[{{"id":"s1","tool":"{dummy_name}","args":{{"value":"temp"}},"depends_on":[],"outputs":"output"}}],'
            '"unsupported_clauses":[]}'
        )
        plan = plan_general_command("check the dummy sensor", model_fn=lambda _p: fake_llm_json)
        ok, msg, ordered = validate_plan(plan)
        assert ok is True, msg
        assert len(ordered) == 1 and ordered[0].tool == dummy_name
    finally:
        TOOL_REGISTRY.pop(dummy_name, None)


def test_chibi_chat_and_form_command_gated_by_flag(monkeypatch) -> None:
    from computer_use.flags import FeatureFlags

    monkeypatch.delenv("CHIBI_GENERAL_PLANNER_ENABLED", raising=False)
    assert FeatureFlags.general_planner_enabled() is False
    monkeypatch.setenv("CHIBI_GENERAL_PLANNER_ENABLED", "1")
    assert FeatureFlags.general_planner_enabled() is True
    monkeypatch.delenv("CHIBI_GENERAL_PLANNER_ENABLED", raising=False)

    main_py = Path(__file__).resolve().parents[2] / "desktop_dongle" / "chibi" / "main.py"
    src = main_py.read_text(encoding="utf-8")
    assert "def _try_general_planner(" in src
    assert "FeatureFlags.general_planner_enabled()" in src
    # Verify old parsers remain intact as the flag-OFF fallback
    assert "parse_command_intent(" in src
    assert "parse_operator_plan(" in src
    assert "parse_multi_step_command(" in src
    assert "auto_model_call(" in src


def test_try_general_planner_does_not_run_when_flag_unset(monkeypatch) -> None:
    """Task 1: with CHIBI_GENERAL_PLANNER_ENABLED unset, _try_general_planner must bail immediately."""
    import importlib.util
    import types
    import computer_use.planner as planner_mod
    import computer_use.plan_executor as pe_mod

    monkeypatch.delenv("CHIBI_GENERAL_PLANNER_ENABLED", raising=False)
    called = []
    monkeypatch.setattr(planner_mod, "plan_general_command", lambda *_a, **_kw: called.append("plan"))
    monkeypatch.setattr(pe_mod, "GeneralPlanExecutor", lambda *_a, **_kw: called.append("exec"))

    main_py = Path(__file__).resolve().parents[2] / "desktop_dongle" / "chibi" / "main.py"
    spec = importlib.util.spec_from_file_location("chibi_main_t1", main_py)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    dummy = types.SimpleNamespace(_emit=lambda **_kw: called.append("emit"), _bridge_runtime=None)
    result = mod.Bridge._try_general_planner(dummy, "r1", "search X and send to telegram")
    assert result is False
    assert called == []


def test_partial_whatsapp_card_never_shows_succeeded(tmp_path: Path) -> None:
    """Section 5: 'search X and send to WhatsApp' yields PARTIAL, never Done (SUCCEEDED)."""
    plan = parse_multi_step_command("search X and send to WhatsApp", tmp_path)
    assert plan.has_unsupported is True
    assert plan.final_status == "PARTIAL"
    assert plan.final_status != "SUCCEEDED"
    assert "send to WhatsApp" in plan.unsupported_clauses
    assert "Did:" in plan.explanation
    assert "Can't do yet:" in plan.explanation
    assert "Done (SUCCEEDED)" not in plan.explanation
