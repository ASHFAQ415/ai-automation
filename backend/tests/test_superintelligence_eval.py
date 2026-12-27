"""Tests for FALTU Superintelligence Milestone 1 & FSE Benchmark Framework.

Covers:
- Reasoning Traces data structure and serialization
- Assumption Checker: premise audit & fragile pattern detection
- Meta-Reasoner: 6 meta-cognitive questions, mode selection, missing evidence
- Independent Verifier: syntax validation, dangerous call detection, capability checks
- Cognitive Core: deliberate planning, multi-pass reasoning, trace emission
- FSE Benchmark: 7-dimension Superintelligence Scorecard
- API Routes: /api/intelligence endpoints with authentication & error handling
"""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.services.intelligence import (
    AssumptionChecker,
    CognitiveCore,
    FSEBenchmarkRunner,
    FSEDimension,
    FSEScorecard,
    IndependentVerifier,
    MetaAnalysis,
    MetaReasoner,
    ReasoningStep,
    ReasoningTrace,
    STANDARD_FSE_TASKS,
    VerificationResult,
)
from main import app

TEST_API_KEY = "fse-superintelligence-test-key"


@pytest.fixture(autouse=True)
def setup_auth(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "API_SECRET_KEY", TEST_API_KEY)


# ── 1. Reasoning Traces Tests ────────────────────────────────────────────────

def test_reasoning_trace_creation_and_serialization():
    trace = ReasoningTrace(problem="Optimize async database pool")
    step = trace.add_step(
        subsystem="meta_reasoner",
        title="Premise Check",
        thought="Verified WAL mode is enabled",
        evidence=["PRAGMA journal_mode=WAL"],
        confidence=0.95,
    )
    assert step.step_index == 1
    assert step.subsystem == "meta_reasoner"
    assert len(trace.steps) == 1

    d = trace.to_dict()
    assert d["problem"] == "Optimize async database pool"
    assert len(d["steps"]) == 1
    assert d["steps"][0]["title"] == "Premise Check"
    assert d["steps"][0]["confidence"] == 0.95


# ── 2. Assumption Checker Tests ──────────────────────────────────────────────

def test_assumption_checker_identifies_fragile_patterns():
    text = "Build an auto-deploy system with instant response and unlimited throughput for all languages."
    report = AssumptionChecker.check_assumptions(text)
    assert len(report.risky_assumptions) >= 2
    assert any("zero-latency" in r.lower() or "unconstrained" in r.lower() for r in report.risky_assumptions)
    assert report.validity_score < 0.8
    assert len(report.verified_premises) >= 1


def test_assumption_checker_clean_problem():
    text = "Create a FastAPI endpoint for health check with SQLite WAL."
    report = AssumptionChecker.check_assumptions(text)
    assert len(report.risky_assumptions) == 0
    assert report.validity_score >= 0.95


# ── 3. Meta-Reasoner Tests ───────────────────────────────────────────────────

def test_meta_reasoner_interrogation():
    problem = "Build a complete real estate CRM system with complex multi-role architecture"
    meta = MetaReasoner.evaluate(problem)
    assert isinstance(meta, MetaAnalysis)
    assert meta.is_valid_problem is True
    assert meta.recommended_mode in ("decompose", "multi_agent_consensus")
    assert meta.compute_cost_justified is True
    assert len(meta.suggested_verification_strategy) >= 2
    assert 0.0 <= meta.confidence_rating <= 1.0


def test_meta_reasoner_detects_short_vague_problem():
    vague_problem = "Fix bug"
    meta = MetaReasoner.evaluate(vague_problem)
    assert len(meta.missing_evidence) >= 1
    assert meta.confidence_rating < 0.9


# ── 4. Independent Verifier Tests ────────────────────────────────────────────

def test_independent_verifier_valid_python_syntax():
    valid_code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    res = IndependentVerifier.verify(valid_code)
    assert res.verified is True
    assert res.confidence_score >= 0.8
    assert any("ast parsing succeeded" in p.lower() for p in res.passed_checks)


def test_independent_verifier_flags_syntax_error():
    broken_code = "def broken_func(:\n    return\n"
    res = IndependentVerifier.verify(broken_code)
    assert res.verified is False
    assert any("syntax compilation error" in f.lower() for f in res.failed_checks)
    assert res.escalation_required is True


def test_independent_verifier_flags_dangerous_calls():
    malicious_code = "import os\nos.system('rm -rf /')\n"
    res = IndependentVerifier.verify(malicious_code)
    assert res.verified is False
    assert any("dangerous calls" in f.lower() for f in res.failed_checks)
    assert res.escalation_required is True


def test_independent_verifier_capability_policy_boundary():
    # Attempting deployment.production without approval token
    context = {"capabilities": ["deployment.production"], "approval_token": None}
    res = IndependentVerifier.verify("deployment plan", context=context)
    assert res.verified is False
    assert any("approval token" in f.lower() for f in res.failed_checks)


# ── 5. Cognitive Core Deliberation Pipeline Tests ────────────────────────────

def test_cognitive_core_deliberation_pipeline():
    core = CognitiveCore()
    payload, trace = core.deliberate_and_plan("Build an automated lead intake webhook for Telegram bot")

    assert payload["status"] == "APPROVED"
    assert len(payload["plan"]) >= 2
    assert "clarified_problem" in payload
    assert isinstance(trace, ReasoningTrace)
    assert len(trace.steps) == 3  # meta_reasoner, cognitive_core, verifier
    assert trace.verified is True
    assert trace.overall_confidence > 0.5


# ── 6. FSE Benchmark Tests ───────────────────────────────────────────────────

def test_fse_benchmark_execution_and_scorecard():
    runner = FSEBenchmarkRunner()
    # Run on first 4 standard tasks across different dimensions
    tasks_subset = STANDARD_FSE_TASKS[:4]
    scorecard: FSEScorecard = runner.run_benchmark(tasks_subset)

    assert scorecard.total_tasks == 4
    assert scorecard.overall_superintelligence_index >= 70.0
    assert scorecard.evaluation_passed is True
    assert FSEDimension.REASONING.value in scorecard.dimension_scores
    assert FSEDimension.KNOWLEDGE.value in scorecard.dimension_scores


# ── 7. HTTP API Routes Tests ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_intelligence_routes_require_authentication():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Without auth header -> 401
        res = await client.post("/api/intelligence/analyze", json={"problem": "Test requirement"})
        assert res.status_code == 401

        # Bad key -> 401
        res_bad = await client.post(
            "/api/intelligence/analyze",
            headers={"X-Api-Key": "wrong-secret"},
            json={"problem": "Test requirement"},
        )
        assert res_bad.status_code == 401


@pytest.mark.asyncio
async def test_api_analyze_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/intelligence/analyze",
            headers={"X-Api-Key": TEST_API_KEY},
            json={"problem": "Build an async webhook receiver with rate limiting"},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["is_valid_problem"] is True
        assert "recommended_mode" in data
        assert "confidence_rating" in data


@pytest.mark.asyncio
async def test_api_plan_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/intelligence/plan",
            headers={"X-Api-Key": TEST_API_KEY},
            json={"problem": "Create a secure billing summary export in CSV"},
        )
        assert res.status_code == 200
        data = res.json()
        assert "result" in data
        assert "trace" in data
        assert data["result"]["status"] == "APPROVED"
        assert len(data["trace"]["steps"]) >= 2


@pytest.mark.asyncio
async def test_api_verify_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/intelligence/verify",
            headers={"X-Api-Key": TEST_API_KEY},
            json={
                "candidate_output": "def safe_query():\n    return 'SELECT 1'\n",
                "min_confidence": 0.7,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["verified"] is True
        assert data["confidence_score"] >= 0.7


@pytest.mark.asyncio
async def test_api_subsystems_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(
            "/api/intelligence/subsystems",
            headers={"X-Api-Key": TEST_API_KEY},
        )
        assert res.status_code == 200
        data = res.json()
        assert len(data["subsystems"]) == 8
        names = [s["name"] for s in data["subsystems"]]
        assert "Cognitive Core" in names
        assert "Meta-Reasoning Engine" in names
        assert "Verification Intelligence" in names
