"""Phase 2 Verification: Dots Multi-Agent Routing, Isolation, and Anti-Injection.

Evaluates fast-path routing accuracy, LLM intent classification, Dot block constraints,
per-dot session memory isolation, and prompt injection mitigation.
"""
from __future__ import annotations

import pytest
from starlette.testclient import TestClient
from unittest.mock import AsyncMock, patch

from app.database import init_db
from main import app
from app.services.dots_engine import (
    DOTS,
    classify_intent,
    execute_dot,
)
from app.services.react_agent import _parse_action_and_input


def test_dots_specifications_and_constraints():
    """Verify each Dot is strictly defined with tailored personas and block sets."""
    assert len(DOTS) >= 4
    for key in ["lead", "build", "sales", "ops"]:
        assert key in DOTS
        dot = DOTS[key]
        assert len(dot.block_ids) > 0
        assert dot.persona != ""
        assert dot.name == key


@pytest.mark.asyncio
async def test_fast_path_router_accuracy():
    """Benchmark labeled utterances against fast-path classifier."""
    eval_set = [
        ("Show me all hot leads in the database", "lead"),
        ("Who is the client for lead #42?", "lead"),
        ("Send the weekly lead digest", "lead"),
        ("What is the status of project build #105?", "build"),
        ("Did the verification gates pass for the app deliverable?", "build"),
        ("Trigger a fresh build for lead 5", "build"),
        ("Generate an invoice of 50000 rupees for Acme", "sales"),
        ("How much revenue have we collected this month?", "sales"),
        ("Prepare the billing quote for client John", "sales"),
        ("Show system telemetry and RTX GPU health", "ops"),
        ("Give me the executive daily brief", "ops"),
    ]

    for utterance, expected_domain in eval_set:
        detected = await classify_intent(utterance)
        assert detected == expected_domain, f"Failed on '{utterance}': got {detected}, expected {expected_domain}"


@pytest.mark.asyncio
async def test_llm_intent_classifier_fallback():
    """Verify LLM classifier resolves ambiguous queries where keywords don't trigger."""
    ambiguous_query = "What needs my executive attention right now?"
    with patch("app.services.dots_engine.call_llm", new=AsyncMock(return_value="ops")):
        domain = await classify_intent(ambiguous_query)
        assert domain == "ops"


def test_anti_prompt_injection_numeric_fallback_rejected():
    """Verify non-READ actions reject heuristic numeric parsing when JSON is missing."""
    # Attempt injection for trigger_build with plain text instead of valid JSON
    injected_text = """Thought: I should trigger the build right now.
Action: trigger_build
Action Input: 42
"""
    action, args = _parse_action_and_input(injected_text)
    assert action == "trigger_build"
    # Because trigger_build is IRREVERSIBLE, heuristic numeric fallback MUST be rejected
    assert args is None


def test_safe_read_numeric_fallback_accepted():
    """Verify safe READ actions accept friendly numeric shorthand."""
    read_text = """Thought: Let me check lead details.
Action: get_lead_detail
Action Input: 42
"""
    action, args = _parse_action_and_input(read_text)
    assert action == "get_lead_detail"
    assert args == {"lead_id": 42}


@pytest.mark.asyncio
async def test_isolated_session_memory_in_dot_execution():
    """Verify each Dot uses a scoped session_id suffix preventing context bleeding."""
    await init_db()

    with patch("app.services.dots_engine.run_react_agent", new=AsyncMock(return_value="Lead report ready.")) as mock_agent:
        title, resp = await execute_dot(
            dot_name="lead",
            base_session_id="tg_chat_888",
            user_message="Find leads",
        )

        assert "LeadDot" in title
        assert resp == "Lead report ready."
        mock_agent.assert_called_once()
        # Verify scoped session_id passed
        call_kwargs = mock_agent.call_args[1] if mock_agent.call_args[1] else {}
        session_arg = mock_agent.call_args[0][0] if mock_agent.call_args[0] else call_kwargs.get("session_id")
        assert session_arg == "tg_chat_888:lead"


def test_qwen3_4b_strict_dot_assignment_and_no_leakage():
    """Verify qwen3:4b is assigned ONLY to the designated local execution dots."""
    expected_qwen_dots = {
        "lead", "build", "ops", "planner", "researcher",
        "cleaner", "deslop", "qa", "spatial", "web_design", "instagram", "search",
    }
    non_qwen_dots = {
        "sales", "leadership", "office_hours", "design_critic",
        "reviewer", "cso", "doc_engineer", "devops",
        "self_improving", "opencode", "github_dev", "investigator", "tester",
        "reverse_engineer",
    }

    for dot_id, dot in DOTS.items():
        if dot_id in expected_qwen_dots:
            assert dot.default_model_provider == "ollama", f"Dot {dot_id} should use ollama"
            assert dot.preferred_model == "qwen3:4b", f"Dot {dot_id} should prefer qwen3:4b"
        elif dot_id in non_qwen_dots:
            assert dot.preferred_model != "qwen3:4b", f"Non-qwen dot {dot_id} must not use qwen3:4b"
            assert "qwen" not in (dot.preferred_model or "").lower(), f"Dot {dot_id} should not request qwen model"


def test_dot_api_registry_and_dispatch_contract(monkeypatch):
    """Verify the canonical dot HTTP contract exposes registry metadata and dispatch behavior."""
    from app.config import settings
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)
    monkeypatch.setattr(settings, "API_SECRET_KEY", "test-key-dots")
    client = TestClient(app, raise_server_exceptions=False, headers={"X-Api-Key": "test-key-dots"})

    registry_resp = client.get("/api/dots")
    assert registry_resp.status_code == 200, registry_resp.text
    registry = registry_resp.json()
    assert registry["count"] >= 31
    assert any(d["name"] == "lead" for d in registry["dots"])

    details_resp = client.get("/api/dots/lead")
    assert details_resp.status_code == 200, details_resp.text
    lead_details = details_resp.json()
    assert lead_details["name"] == "lead"
    assert lead_details["title"]

    with patch("app.services.dots_engine.run_react_agent", new=AsyncMock(return_value="API route ok.")):
        dispatch_resp = client.post(
            "/api/dots/dispatch",
            json={"dot_name": "lead", "user_message": "Find new leads", "session_id": "route_contract_test"},
        )
    assert dispatch_resp.status_code == 200, dispatch_resp.text
    body = dispatch_resp.json()
    assert body["dot_name"] == "lead"
    assert body["response"] == "API route ok."

    bad_resp = client.post(
        "/api/dots/dispatch",
        json={"dot_name": "missing_dot", "user_message": "invalid route", "session_id": "route_contract_test"},
    )
    assert bad_resp.status_code == 404
    assert "Unknown dot" in bad_resp.json()["detail"]


def test_specialist_dot_for_file_routing():
    """Verify get_specialist_dot_for_file accurately assigns each project file to its domain Dot."""
    from app.services.dots_engine import get_specialist_dot_for_file

    # Frontend files -> WebDesignDot
    assert get_specialist_dot_for_file("index.html").name == "web_design"
    assert get_specialist_dot_for_file("styles.css").name == "web_design"
    assert get_specialist_dot_for_file("app.js").name == "web_design"
    assert get_specialist_dot_for_file("static/bundle.js").name == "web_design"

    # Backend Python files -> OpenCodeDot
    assert get_specialist_dot_for_file("main.py").name == "opencode"
    assert get_specialist_dot_for_file("database.py").name == "opencode"
    assert get_specialist_dot_for_file("models.py").name == "opencode"

    # Contract Tests -> TestingDot
    assert get_specialist_dot_for_file("test_main.py").name == "tester"
    assert get_specialist_dot_for_file("api_test.py").name == "tester"

    # Documentation -> DocEngineerDot
    assert get_specialist_dot_for_file("README.md").name == "doc_engineer"
    assert get_specialist_dot_for_file("TUTORIAL.md").name == "doc_engineer"

    # Scaffolding / DevOps -> DevOpsDot
    assert get_specialist_dot_for_file("requirements.txt").name == "devops"
    assert get_specialist_dot_for_file(".env").name == "devops"
    assert get_specialist_dot_for_file("run_local.bat").name == "devops"


