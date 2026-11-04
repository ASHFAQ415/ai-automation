"""Deterministic Verification Suite for the Spatial Intelligence Dot & God's Eye View Integration.
"""
from pathlib import Path
import pytest
from app.graph.engine import WorkflowGraphEngine
from app.graph.nodes import SpatialIntelligenceNode
from app.graph.state import LeadGraphState, NodeID
from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.dots_engine import DOTS, classify_intent


@pytest.mark.asyncio
async def test_spatial_intel_node_execution():
    """Verify that SpatialIntelligenceNode detects geospatial requirements and enriches state."""
    node = SpatialIntelligenceNode()
    state = LeadGraphState(
        lead_id=999,
        client_name="Defence Recon Agency",
        requirement="Need a real-time satellite reconnaissance and maritime AIS tracking globe HUD.",
        score=85,
    )

    result_state = await node.execute(state, None)
    assert result_state.current_node == NodeID.SPATIAL_INTEL_ANALYZER
    assert result_state.spatial_intelligence_spec is not None
    assert result_state.spatial_intelligence_spec["spatial_enabled"] is True
    assert "Orbital Satellites & ISS Telemetry" in result_state.spatial_intelligence_spec["layers"]
    assert "God's Eye View 3D Globe" in result_state.tech_stack


def test_topology_includes_spatial_dot():
    """Verify that WorkflowGraphEngine topology exports the new Spatial Intelligence dot."""
    engine = WorkflowGraphEngine()
    topo = engine.get_topology()
    node_ids = [n["id"] for n in topo["nodes"]]
    assert NodeID.SPATIAL_INTEL_ANALYZER.value in node_ids

    # Check edges exist
    edges = topo["edges"]
    spatial_in = any(e["to"] == NodeID.SPATIAL_INTEL_ANALYZER.value for e in edges)
    spatial_out = any(e["from"] == NodeID.SPATIAL_INTEL_ANALYZER.value for e in edges)
    assert spatial_in
    assert spatial_out


def test_dev_team_pipeline_spatial_dot():
    """Verify DevTeamPipeline.run_spatial_intel_dot behavior with projects/gods_eye_view."""
    project_dir = Path("d:/New folder (3)/ai automation/projects/gods_eye_view")
    report = dev_team_pipeline.run_spatial_intel_dot(
        requirement="Deploy an interactive 3D satellite reconnaissance globe with flight vectors",
        project_dir=project_dir,
    )
    assert report["spatial_detected"] is True
    assert report["hud_verified"] is True
    assert "NORAD / CelesTrak Satellite Orbits" in report["recommended_layers"]


@pytest.mark.asyncio
async def test_spatial_dot_in_dots_engine():
    """Verify SpatialDot registration and fast-path intent routing in DOTS swarm."""
    assert "spatial" in DOTS, "SpatialDot must be registered in DOTS"
    dot = DOTS["spatial"]
    assert "SpatialDot" in dot.title
    assert "satellite" in dot.persona.lower()
    assert dot.name == "spatial"

    # Fast-path intent classification
    intent_satellite = await classify_intent("We need real-time satellite reconnaissance and 3D globe tracking")
    assert intent_satellite == "spatial"

    intent_godseye = await classify_intent("Build a gods eye view geospatial intelligence HUD with flight radar")
    assert intent_godseye == "spatial"
