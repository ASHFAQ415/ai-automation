"""Integration tests for SelfImprovingDot, SelfImprovingHub, and Scalability Profiler."""
import pytest
from app.blocks import BlockRegistry
from app.services.dots_engine import DOTS, classify_intent
from app.services.self_improving_hub import (
    _classify_error,
    _fingerprint,
    HotspotTracker,
)


def test_self_improving_dot_specification():
    """Verify SelfImprovingDot is configured as the master agent."""
    si = DOTS.get("self_improving")
    assert si is not None, "SelfImprovingDot must be registered in DOTS"
    assert "Master Autonomous Self-Improving & Scaling Agent" in si.title
    assert si.default_model_provider == "opencode"
    assert si.max_steps >= 8

    # Required key tool blocks
    expected_blocks = {
        "self_improve",
        "scalability_profile",
        "run_automated_tests",
        "read_code_file",
        "write_code_file",
        "code_search",
        "git_ops",
        "security_scan",
        "get_telemetry",
    }
    for b in expected_blocks:
        assert b in si.block_ids, f"Block '{b}' must be in SelfImprovingDot blocks"


@pytest.mark.asyncio
async def test_problem_and_scalability_intent_classification():
    """Verify that user reporting wrong behavior, errors, bugs, or scalability routes to SelfImprovingDot."""
    test_prompts = [
        "something is wrong with the database connection",
        "there is a critical bug in billing calculation",
        "this function broke after refactoring",
        "analyze and improve system scalability bottlenecks",
        "why is the server failing to respond?",
        "we need to optimize and scale concurrency",
    ]
    for prompt in test_prompts:
        domain = await classify_intent(prompt)
        assert domain == "self_improving", f"Prompt '{prompt}' should classify as self_improving, got '{domain}'"


@pytest.mark.asyncio
async def test_scalability_profiler_block():
    """Verify ScalabilityProfileBlock runs and outputs structured diagnostic data."""
    block = BlockRegistry.get("scalability_profile")
    assert block is not None, "ScalabilityProfileBlock must be registered in BlockRegistry"

    input_data = block.input_schema(target_path="backend/app/blocks", check_async_blocking=True, check_db_queries=True)
    output = await block.run(input_data)

    assert output.target == "backend/app/blocks"
    assert 0 <= output.scalability_score <= 100
    assert isinstance(output.blocking_patterns_found, int)
    assert isinstance(output.recommendations, list)
    assert len(output.recommendations) >= 1


def test_hotspot_tracker_and_scalability_report():
    """Verify HotspotTracker tracks frequency and refactoring needs."""
    tracker = HotspotTracker()
    tracker.record("backend/app/services/api.py", "network_error", success=False)
    tracker.record("backend/app/services/api.py", "network_error", success=False)
    tracker.record("backend/app/services/api.py", "network_error", success=False)
    tracker.record("backend/app/services/db.py", "performance", success=True)

    hotspots = tracker.top_hotspots(5)
    assert len(hotspots) == 2
    top = hotspots[0]
    assert top["file"] == "backend/app/services/api.py"
    assert top["hits"] == 3
    assert top["needs_refactor"] is True

    report_text = tracker.report()
    assert "REFACTOR NEEDED" in report_text


def test_error_classification_and_fingerprinting():
    """Verify error classifier handles common developer reports."""
    assert _classify_error("ModuleNotFoundError: No module named foo") == "import_error"
    assert _classify_error("AttributeError: object has no attribute 'bar'") == "attribute_error"
    assert _classify_error("pytest failed on assert x == y") == "test_failure"
    assert _classify_error("the application is very slow and high memory leak") == "performance"
    assert _classify_error("need to handle concurrent scale and parallel load") == "scalability"

    fp1 = _fingerprint("bug in login", "auth.py")
    fp2 = _fingerprint("bug in login", "auth.py")
    assert fp1 == fp2
