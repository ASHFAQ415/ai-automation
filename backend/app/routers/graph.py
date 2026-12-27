"""Graph inspection router for reviewers, debuggers, and monitoring dashboards."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import require_api_key
from app.graph import workflow_graph

router = APIRouter(prefix="/api/graph", tags=["Graph Engineering"])


@router.get("/topology")
async def get_graph_topology():
    """Return the complete DAG topology specification (nodes, edges, human gates)."""
    return workflow_graph.get_topology()


@router.get("/state/{lead_id}", dependencies=[Depends(require_api_key)])
async def get_lead_graph_state(lead_id: int, db: AsyncSession = Depends(get_db)):
    """Inspect the live execution state and audit trail for a specific lead workflow."""
    try:
        state = await workflow_graph.initialize_lead_state(lead_id, db)
        return state
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/3d-topology")
def get_3d_orbital_topology():
    """Return the 3D Cybernetic Orbital Swarm topology for F.A.L.T.U.
    
    Includes 3 orbital tracks, 31 specialist dots rendered as custom 3D pods
    (holographic screens, database cylinders, server cubes, satellite probes),
    photon energy links, and live ISS orbital coordinates.
    """
    import math
    from app.services.dots_engine import DOTS

    # 3 Concentric Cybernetic Orbital Shells
    shells = [
        {"id": "orbit_core", "name": "Core Strategy & Ingress", "radius": 140, "inclination": 12, "speed": 0.0055, "color": "#00f2fe"},
        {"id": "orbit_eng", "name": "Engineering & Architecture", "radius": 240, "inclination": -20, "speed": 0.0038, "color": "#7928ca"},
        {"id": "orbit_outer", "name": "Verification, Growth & Spatial", "radius": 340, "inclination": 35, "speed": 0.0024, "color": "#00df89"},
    ]

    # Map dots to orbital shells (All 34 Swarm Dots Allocated)
    shell_assignments = {
        "orbit_core": [
            "intelligence", "lead", "sales", "ops", "leadership", "office_hours", "grill", "investigator",
        ],
        "orbit_eng": [
            "architect", "planner", "opencode", "github_dev", "reviewer", "cleaner",
            "deslop", "design_critic", "web_design", "frontend", "unslop", "reverse_engineer",
        ],
        "orbit_outer": [
            "build", "qa", "tester", "cso", "doc_engineer", "devops",
            "self_improving", "growth", "find_skills", "search", "instagram", "spatial", "researcher", "clip", "career",
        ],
    }

    # Map specific dot roles to 3D pod archetypes (from reference architecture)
    pod_archetypes = {
        "lead": "data_cylinder",
        "sales": "data_cylinder",
        "growth": "hologram_screen",
        "ops": "hologram_screen",
        "qa": "hologram_screen",
        "tester": "hologram_screen",
        "cso": "hologram_screen",
        "doc_engineer": "hologram_screen",
        "frontend": "hologram_screen",
        "design_critic": "hologram_screen",
        "unslop": "hologram_screen",
        "opencode": "server_cluster",
        "architect": "server_cluster",
        "build": "server_cluster",
        "cleaner": "server_cluster",
        "deslop": "server_cluster",
        "devops": "server_cluster",
        "self_improving": "server_cluster",
        "github_dev": "server_cluster",
        "web_design": "server_cluster",
        "leadership": "strategy_nexus",
        "office_hours": "strategy_nexus",
        "grill": "strategy_nexus",
        "planner": "strategy_nexus",
        "intelligence": "strategy_nexus",
        "spatial": "satellite_station",
        "search": "satellite_station",
        "reverse_engineer": "satellite_station",
        "researcher": "satellite_station",
        "instagram": "satellite_station",
        "find_skills": "satellite_station",
        "investigator": "satellite_station",
        "clip": "satellite_station",
        "career": "satellite_station",
    }

    nodes = []
    # Core Central Radiant Amber Fusion Reactor
    nodes.append({
        "id": "faltu_core",
        "name": "F.A.L.T.U COGNITIVE CORE",
        "category": "core",
        "role": "Autonomous Swarm Nexus & Reasoning Fusion Reactor",
        "radius": 0,
        "orbit": "center",
        "pod_type": "fusion_core",
        "size": 24,
        "color": "#f5a623",
        "emissive": "#ff9900",
        "speed": 0,
        "phase": 0,
        "provider": "Ollama (RTX 3050) + Groq + OpenRouter Cascade",
        "slash_cmd": "/intelligence",
    })

    # Distribute dots along orbits
    for shell in shells:
        dot_keys = shell_assignments.get(shell["id"], [])
        count = len(dot_keys)
        for i, dot_key in enumerate(dot_keys):
            spec = DOTS.get(dot_key)
            if not spec:
                continue
            phase = (2 * math.pi * i) / max(1, count)
            pod_type = pod_archetypes.get(dot_key, "server_cluster")
            nodes.append({
                "id": dot_key,
                "name": spec.name,
                "role": spec.title or spec.persona[:80],
                "category": shell["id"],
                "orbit": shell["id"],
                "orbit_radius": shell["radius"],
                "orbit_inclination": shell["inclination"],
                "pod_type": pod_type,
                "speed": shell["speed"],
                "phase": phase,
                "size": 10,
                "color": shell["color"],
                "provider": spec.default_model_provider,
                "slash_cmd": f"/{dot_key.replace('_', '-')}",
            })

    # Photon Energy Links / Data Beams
    links = [
        {"source": "faltu_core", "target": "intelligence", "type": "nexus"},
        {"source": "faltu_core", "target": "lead", "type": "ingress"},
        {"source": "lead", "target": "planner", "type": "spec"},
        {"source": "planner", "target": "architect", "type": "architecture"},
        {"source": "architect", "target": "frontend", "type": "design_system"},
        {"source": "frontend", "target": "web_design", "type": "tokens"},
        {"source": "frontend", "target": "unslop", "type": "anti_slop"},
        {"source": "design_critic", "target": "frontend", "type": "critique"},
        {"source": "architect", "target": "opencode", "type": "build"},
        {"source": "opencode", "target": "build", "type": "synthesis"},
        {"source": "build", "target": "reviewer", "type": "verify"},
        {"source": "reviewer", "target": "qa", "type": "qa"},
        {"source": "qa", "target": "self_improving", "type": "eval_loop"},
        {"source": "self_improving", "target": "faltu_core", "type": "evolution"},
        {"source": "qa", "target": "growth", "type": "growth"},
        {"source": "leadership", "target": "faltu_core", "type": "command"},
        {"source": "spatial", "target": "faltu_core", "type": "telemetry"},
        {"source": "clip", "target": "faltu_core", "type": "media_stream"},
        {"source": "career", "target": "faltu_core", "type": "talent_feed"},
    ]

    # Live ISS / Satellite coordinates (Analytical ephemeris model for instant sub-millisecond response)
    import time
    now_ts = int(time.time())
    period_sec = 92.68 * 60.0
    phase_iss = ((now_ts % period_sec) / period_sec) * 2 * math.pi
    lat_iss = round(51.64 * math.sin(phase_iss), 4)
    lon_iss = round(((now_ts * 0.066) % 360.0) - 180.0, 4)
    spatial_live = {
        "target": "ISS (ZARYA)",
        "latitude": lat_iss,
        "longitude": lon_iss,
        "altitude_km": 418.5,
        "velocity_kmh": 27580.0,
    }

    return {
        "system": "F.A.L.T.U 3D Orbital Intelligence Swarm",
        "shells": shells,
        "nodes": nodes,
        "links": links,
        "spatial_live": spatial_live,
        "total_nodes": len(nodes),
    }
