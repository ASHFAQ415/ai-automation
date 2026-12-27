"""Unit and integration tests for F.A.L.T.U Swarm Orchestrator and 32-Dot Knowledge Catalog."""
import asyncio
from unittest.mock import AsyncMock, patch
import pytest

from app.blocks import BlockRegistry
from app.blocks.swarm_blocks import (
    ShortlistSwarmDotsBlock,
    ShortlistSwarmDotsInput,
    OrchestrateDotPipelineBlock,
    OrchestrateDotPipelineInput,
)
from app.services.dots_engine import DOTS, classify_intent
from app.services.intelligence.swarm_orchestrator import (
    DOT_PROFILES,
    DotCategory,
    DotPipelineStep,
    SwarmOrchestrator,
    SwarmPipeline,
    SwarmExecutionResult,
    swarm_orchestrator,
)


def test_32_dot_knowledge_catalog_completeness():
    """Verify that all 32 dots in DOTS have a rich profile in the knowledge catalog."""
    assert len(DOT_PROFILES) == 32
    assert set(DOT_PROFILES.keys()) == set(DOTS.keys())

    for dot_name, profile in DOT_PROFILES.items():
        assert profile.name == dot_name
        assert profile.title
        assert isinstance(profile.category, DotCategory)
        assert len(profile.domains) >= 1
        assert len(profile.block_ids) >= 1
        assert profile.preferred_model
        assert len(profile.output_artifacts) >= 1


def test_catalog_summary_generation():
    """Verify that the compact catalog summary describes all dots concisely."""
    summary = swarm_orchestrator.get_catalog_summary()
    assert "# F.A.L.T.U 32-Dot Specialist Swarm Catalog:" in summary
    for dot_name in DOTS.keys():
        assert f"`{dot_name}`" in summary


def test_shortlist_dots_for_login_and_auth():
    """Verify that a login page request decomposes into Design -> Anti-Slop -> Backend -> CSO -> Tester."""
    task = "Build a modern responsive login page with JWT auth and SQLite user database"
    pipeline = swarm_orchestrator.shortlist_dots(task)

    assert pipeline.total_steps == 5
    step_dots = [s.dot_name for s in pipeline.steps]
    assert step_dots == ["web_design", "unslop", "build", "cso", "tester"]
    assert pipeline.steps[0].step_number == 1
    assert "HTML" in pipeline.steps[0].subtask_purpose or "layout" in pipeline.steps[0].subtask_purpose
    assert pipeline.steps[1].dot_name == "unslop"
    assert "FastAPI" in pipeline.steps[2].subtask_purpose
    assert "OWASP" in pipeline.steps[3].subtask_purpose or "injection" in pipeline.steps[3].subtask_purpose
    assert pipeline.steps[4].dot_name == "tester"


def test_shortlist_dots_for_code_review_and_refactor():
    """Verify that a refactoring request shortlists Investigator -> Cleaner -> Reviewer -> Tester."""
    task = "Audit and refactor backend routing to eliminate dead code and simplify functions"
    pipeline = swarm_orchestrator.shortlist_dots(task)

    assert pipeline.total_steps == 4
    step_dots = [s.dot_name for s in pipeline.steps]
    assert step_dots == ["investigator", "cleaner", "reviewer", "tester"]


def test_shortlist_dots_for_growth_and_seo():
    """Verify that a growth/landing page task shortlists Office Hours -> Web Design -> Unslop -> Growth."""
    task = "Create a high-converting landing page with SEO meta tags and sitemap"
    pipeline = swarm_orchestrator.shortlist_dots(task)

    assert pipeline.total_steps == 4
    step_dots = [s.dot_name for s in pipeline.steps]
    assert step_dots == ["office_hours", "web_design", "unslop", "growth"]


def test_shortlist_dots_for_security_audit():
    """Verify that a security vulnerability task shortlists CSO -> Investigator -> Tester."""
    task = "Check for secret leaks, OWASP injection vulnerabilities, and harden auth endpoints"
    pipeline = swarm_orchestrator.shortlist_dots(task)

    assert pipeline.total_steps == 3
    step_dots = [s.dot_name for s in pipeline.steps]
    assert step_dots == ["cso", "investigator", "tester"]


def test_shortlist_dots_max_dots_clipping():
    """Verify that the max_dots constraint strictly bounds pipeline length."""
    task = "Build a login page with auth and database"
    pipeline = swarm_orchestrator.shortlist_dots(task, max_dots=3)

    assert pipeline.total_steps == 3
    assert len(pipeline.steps) == 3
    assert [s.step_number for s in pipeline.steps] == [1, 2, 3]


def test_condense_context_extracts_code_and_bullets():
    """Verify that raw verbose output is condensed into clean code and key takeaways."""
    raw_output = """
    Here is some verbose debugging text that would normally overflow the context window of a local LLM.
    We investigated the DOM tree and identified these points:
    - Primary input #email is missing autocomplete
    - Password form requires show/hide toggle
    - Form action points to /api/auth/login

    ```html
    <form id="auth-form" action="/api/auth/login" method="POST">
      <input type="email" id="email" required />
      <input type="password" id="password" required />
      <button type="submit">Sign In</button>
    </form>
    ```

    Random chatter and explanations that can safely be omitted for the backend specialist.
    """
    condensed = swarm_orchestrator.condense_context("web_design", raw_output, max_chars=800)

    assert "### [Handed off from WEB_DESIGN]:" in condensed
    assert "<form id=\"auth-form\"" in condensed
    assert "Primary input #email is missing autocomplete" in condensed
    assert len(condensed) <= 850


def test_swarm_blocks_registration():
    """Verify that shortlist_swarm_dots and orchestrate_dot_pipeline blocks are registered."""
    block_shortlist = BlockRegistry.get("shortlist_swarm_dots")
    assert block_shortlist is not None
    assert block_shortlist.id == "shortlist_swarm_dots"

    block_orchestrate = BlockRegistry.get("orchestrate_dot_pipeline")
    assert block_orchestrate is not None
    assert block_orchestrate.id == "orchestrate_dot_pipeline"


@pytest.mark.asyncio
async def test_shortlist_swarm_dots_block_run():
    """Verify execution of the ShortlistSwarmDotsBlock."""
    block = ShortlistSwarmDotsBlock()
    inp = ShortlistSwarmDotsInput(task="Build an authentication login page", max_dots=4)
    out = await block.run(inp)

    assert out.task_goal == "Build an authentication login page"
    assert out.total_steps == 4
    assert len(out.steps) == 4
    assert out.steps[0]["dot_name"] == "web_design"


@pytest.mark.asyncio
async def test_sequential_swarm_execution_with_mock_execute():
    """Verify that execute_sequential_swarm runs each step one by one and accumulates deliverables."""
    mock_responses = {
        "web_design": ("WebDesignDot", "```html\n<form id='login'></form>\n```\n- Created login form"),
        "unslop": ("UnslopDot", "- Polished typography to Inter\n- Removed purple AI gradients"),
        "build": ("BuilderDot", "```python\n@app.post('/api/auth/login')\ndef login(): pass\n```"),
    }

    async def mock_execute_dot(dot_name: str, base_session_id: str, user_message: str):
        return mock_responses.get(dot_name, ("SpecialistDot", "Step completed successfully"))

    steps = [
        DotPipelineStep(1, "web_design", "WebDesignDot", "Create UI", "prompt 1", "HTML"),
        DotPipelineStep(2, "unslop", "UnslopDot", "Anti-slop polish", "prompt 2", "Clean UI"),
        DotPipelineStep(3, "build", "BuilderDot", "Create endpoints", "prompt 3", "FastAPI"),
    ]

    status_updates = []
    async def record_status(msg: str):
        status_updates.append(msg)

    with patch("app.services.dots_engine.execute_dot", side_effect=mock_execute_dot):
        result = await swarm_orchestrator.execute_sequential_swarm(
            task="Build a clean login form with backend auth",
            steps=steps,
            base_session_id="test_seq_swarm",
            on_status=record_status,
        )

    assert result.success is True
    assert result.completed_steps == 3
    assert len(result.pipeline.steps) == 3
    assert result.pipeline.steps[0].status == "completed"
    assert result.pipeline.steps[1].status == "completed"
    assert result.pipeline.steps[2].status == "completed"
    assert "F.A.L.T.U SWARM PIPELINE EXECUTION BRIEFING" in result.final_output
    assert len(status_updates) >= 4


@pytest.mark.asyncio
async def test_swarm_slash_and_keyword_routing():
    """Verify that /swarm, /pipeline, /orchestrate, and swarm keywords route to intelligence."""
    queries = [
        "/swarm Build a login page with auth and database",
        "/pipeline Refactor the backend router",
        "/orchestrate Conduct a complete security audit",
        "/multi-dot Build a high converting landing page",
        "/shortlist decompose my SaaS product",
        "swarm nexus orchestrate specialist dots",
        "shortlist dots for my project",
    ]

    for q in queries:
        target_dot = await classify_intent(q)
        assert target_dot == "intelligence", f"Query '{q}' routed to '{target_dot}', expected 'intelligence'"


def test_intelligence_dot_contains_swarm_blocks():
    """Verify that IntelligenceDot has the swarm blocks registered in its block_ids."""
    intelligence_dot = DOTS["intelligence"]
    assert "shortlist_swarm_dots" in intelligence_dot.block_ids
    assert "orchestrate_dot_pipeline" in intelligence_dot.block_ids

