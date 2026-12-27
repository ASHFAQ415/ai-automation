"""Small-effort Smoke & Verification Test Suite for All 24 Dots & Specialized Blocks.

Verifies:
1. All 24 Dots are registered in DOTS with valid personas, providers, and models
2. Every declared block_id across all 24 Dots exists in BlockRegistry
3. Fast-path intent classifier routes utterances to all 24 Dots
4. New spatial blocks (TLE, OpenSky, USGS) execute and return structured telemetry
5. Web documentation block (web_fetch_doc) executes safely
6. Figma inspection block returns structured design tokens and mock flag
7. Isolated Dot execution via route_and_execute / execute_dot
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch
import pytest

from app.blocks import BlockRegistry
from app.blocks.developer_blocks import WebFetchDocBlock, WebFetchDocInput
from app.blocks.spatial_blocks import (
    SpatialOpenSkyFetchBlock,
    SpatialOpenSkyFetchInput,
    SpatialTLEFetchBlock,
    SpatialTLEFetchInput,
    SpatialUSGSFetchBlock,
    SpatialUSGSFetchInput,
)
from app.blocks.web_design_blocks import FigmaInspectDesignBlock, FigmaInspectDesignInput
from app.database import init_db
from app.services.dots_engine import (
    DOTS,
    classify_intent,
    execute_dot,
    route_and_execute,
)


EXPECTED_DOT_NAMES = {
    "lead", "build", "sales", "ops", "github_dev", "investigator",
    "tester", "devops", "self_improving", "opencode", "planner",
    "researcher", "reviewer", "cleaner", "leadership", "office_hours",
    "design_critic", "deslop", "cso", "qa", "doc_engineer",
    "instagram", "web_design", "spatial", "reverse_engineer", "search",
    "growth", "grill", "find_skills", "architect", "intelligence",
    "unslop", "clip", "frontend", "career",
}


def test_all_26_dots_registered():
    """Verify all 35 Dots exist in DOTS specification map."""
    assert set(DOTS.keys()) == EXPECTED_DOT_NAMES
    assert len(DOTS) == 35


def test_every_dot_blocks_exist_in_registry():
    """Verify every block declared by any of the 30 Dots is registered in BlockRegistry."""
    registered_ids = {block.id for block in BlockRegistry.all()}
    missing_by_dot: dict[str, list[str]] = {}

    for dot_name, spec in DOTS.items():
        missing = [
            bid for bid in spec.block_ids
            if bid not in registered_ids and BlockRegistry.resolve_id(bid) not in registered_ids
        ]
        if missing:
            missing_by_dot[dot_name] = missing

    assert not missing_by_dot, f"Missing registered blocks for dots: {missing_by_dot}"


def test_dot_model_providers_valid():
    """Verify model providers and model names are valid (including expanded multi-tier providers)."""
    valid_providers = {"ollama", "opencode", "groq", "openrouter", "nvidia", "bytez"}
    for dot_name, spec in DOTS.items():
        provider = spec.default_model_provider or "ollama"
        assert provider in valid_providers, f"Dot {dot_name} has invalid provider: {provider}"
        # Ensure no dot is assigned the nonexistent openai/gpt-oss-120b model
        if spec.preferred_model:
            assert "gpt-oss-120b" not in spec.preferred_model, (
                f"Dot {dot_name} has invalid model: {spec.preferred_model}"
            )


@pytest.mark.asyncio
async def test_fast_path_routing_all_specialist_domains():
    """Verify intent classifier routes test utterances to expected specialist dots."""
    test_cases = [
        ("Show me the hot leads in the pipeline", "lead"),
        ("What is the status of the current build?", "build"),
        ("Generate an invoice for client Acme", "sales"),
        ("Show system telemetry and CPU metrics", "ops"),
        ("Create a git commit with our latest changes", "github_dev"),
        ("Investigate where the session handler is defined in codebase", "investigator"),
        ("Run pytest test suite for backend", "tester"),
        ("Run a security scan on dependencies", "devops"),
        ("Self-improve and heal this broken parser", "self_improving"),
        ("Write a test-first spec plan for authentication", "planner"),
        ("Propose a full-stack system architecture on NVIDIA NIM", "opencode"),
        ("Fetch the latest documentation for FastAPI 0.110", "researcher"),
        ("Review this code for silent bugs", "reviewer"),
        ("Simplify this class and remove dead code", "cleaner"),
        ("Conduct an executive leadership CEO review", "leadership"),
        ("Let's do YC office hours on our MVP pitch", "office_hours"),
        ("Audit this UI design for anti-slop typography", "design_critic"),
        ("Deslop and deduplicate repeated database helpers", "deslop"),
        ("CSO audit OWASP vulnerability surface", "cso"),
        ("Run real-browser headless Chrome Playwright tests", "qa"),
        ("Generate Diataxis technical documentation", "doc_engineer"),
        ("Score this Instagram reel hook formula", "instagram"),
        ("Build a modern glassmorphic landing page", "web_design"),
        ("Track the live ISS orbit and satellite coordinates", "spatial"),
        ("Reverse engineer this compiled binary and synthesize clean-room code", "reverse_engineer"),
        ("Ask Perplexica to search the web for FastAPI release", "search"),
    ]

    for utterance, expected_dot in test_cases:
        detected = await classify_intent(utterance)
        assert detected == expected_dot, (
            f"Utterance '{utterance}' routed to '{detected}', expected '{expected_dot}'"
        )


@pytest.mark.asyncio
async def test_spatial_tle_fetch_block():
    """Verify SpatialTLEFetchBlock returns valid orbital telemetry (live or synthetic)."""
    block = SpatialTLEFetchBlock()
    input_data = SpatialTLEFetchInput(target="ISS")
    result = await block.run(input_data)

    assert result.success is True
    assert -90.0 <= result.latitude <= 90.0
    assert -180.0 <= result.longitude <= 180.0
    assert result.altitude_km > 300.0
    assert result.velocity_kmh > 20000.0


@pytest.mark.asyncio
async def test_spatial_opensky_fetch_block():
    """Verify SpatialOpenSkyFetchBlock returns structured flight radar vectors."""
    block = SpatialOpenSkyFetchBlock()
    input_data = SpatialOpenSkyFetchInput(limit=4)
    result = await block.run(input_data)

    assert result.success is True
    assert len(result.flights) > 0
    flight = result.flights[0]
    assert "icao24" in flight
    assert "callsign" in flight
    assert "latitude" in flight
    assert "longitude" in flight


@pytest.mark.asyncio
async def test_spatial_usgs_fetch_block():
    """Verify SpatialUSGSFetchBlock returns real-time or baseline seismic telemetry."""
    block = SpatialUSGSFetchBlock()
    input_data = SpatialUSGSFetchInput(min_magnitude=2.0, limit=3)
    result = await block.run(input_data)

    assert result.success is True
    assert len(result.events) > 0
    event = result.events[0]
    assert "place" in event
    assert "magnitude" in event
    assert event["magnitude"] >= 2.0


@pytest.mark.asyncio
async def test_web_fetch_doc_block_validation():
    """Verify WebFetchDocBlock handles invalid URLs and runs cleanly."""
    block = WebFetchDocBlock()

    # Invalid URL test
    invalid_input = WebFetchDocInput(url="not-a-valid-url")
    invalid_result = await block.run(invalid_input)
    assert invalid_result.success is False
    assert "URL must start with" in (invalid_result.error or "")

    # Test input generator smoke check
    test_inp = block.test_input()
    assert test_inp.url.startswith("http")


@pytest.mark.asyncio
async def test_figma_inspect_design_block_mock():
    """Verify FigmaInspectDesignBlock executes gracefully with mock provider."""
    block = FigmaInspectDesignBlock()
    input_data = FigmaInspectDesignInput(file_key="test_figma_key_abc")
    result = await block.run(input_data)

    assert result.success is True
    assert result.is_mock is True
    assert "--figma-primary" in result.tokens
    assert ":root" in result.css_variables


@pytest.mark.asyncio
async def test_dot_execution_isolated_session():
    """Verify execute_dot runs with scoped session_id and returns title + response."""
    await init_db()

    with patch("app.services.dots_engine.run_react_agent", new=AsyncMock(return_value="Orbital telemetry locked.")) as mock_agent:
        title, resp = await execute_dot(
            dot_name="spatial",
            base_session_id="test_sess_001",
            user_message="Track ISS position",
        )
        assert "SpatialDot" in title
        assert resp == "Orbital telemetry locked."
        mock_agent.assert_called_once()
        # Verify isolated session suffix
        call_kwargs = mock_agent.call_args[1]
        assert call_kwargs["session_id"] == "test_sess_001:spatial"


@pytest.mark.asyncio
async def test_route_and_execute_full_loop():
    """Verify route_and_execute handles user query and returns (title, response) tuple."""
    await init_db()

    with patch("app.services.dots_engine.run_react_agent", new=AsyncMock(return_value="Lead report complete.")):
        title, resp = await route_and_execute(
            base_session_id="vibe_cli_session",
            user_message="Show me recent leads",
        )
        assert "LeadDot" in title
        assert resp == "Lead report complete."


@pytest.mark.asyncio
async def test_every_single_dot_execution_and_expected_output():
    """Execute all 24 Dots through execute_dot and verify expected outputs and parameters."""
    await init_db()

    for dot_name, spec in DOTS.items():
        expected_resp = f"Executed {dot_name} with success."
        with patch("app.services.dots_engine.run_react_agent", new=AsyncMock(return_value=expected_resp)) as mock_agent:
            title, resp = await execute_dot(
                dot_name=dot_name,
                base_session_id="smoke_suite",
                user_message=f"Ping {dot_name}",
            )
            assert title == spec.title, f"Dot {dot_name} title mismatch: got {title}, expected {spec.title}"
            assert resp == expected_resp, f"Dot {dot_name} response mismatch: got {resp}"
            mock_agent.assert_called_once()
            call_kwargs = mock_agent.call_args[1]
            assert call_kwargs["session_id"] == f"smoke_suite:{dot_name}"
            assert call_kwargs["persona_prompt"] == spec.build_persona()
            assert call_kwargs["allowed_blocks"] == spec.block_ids
            assert call_kwargs["preferred_model_provider"] == spec.default_model_provider
            assert call_kwargs["preferred_model"] == spec.preferred_model
            assert call_kwargs["max_steps"] == spec.max_steps
