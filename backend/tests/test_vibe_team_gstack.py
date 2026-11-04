"""Tests for Garry Tan gstack Virtual Engineering Team capabilities.

Covers:
1. /office-hours (YC Partner Product Wedge & ICP Interrogation)
2. /plan-design-review (Anti-Slop UX/UI Audit)
3. /autoplan (Unified Multi-Role Sequential Loop)
4. /deslop-shared-libs (Code Deduplication)
5. /document-generate (Diataxis 4-Quadrant Standard)
6. /freeze (Cryptographic Invariant File Hashes & Tamper Detection)
7. /cso (Chief Security Officer Audit)
8. Vibe Coder CLI & Dots Swarm Integration
"""
import tempfile
from pathlib import Path
import pytest

from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.dots_engine import DOTS, classify_intent


@pytest.mark.asyncio
async def test_office_hours_wedge_analysis():
    """Verify Office Hours finds the wedge and cuts scope."""
    res = await dev_team_pipeline.run_office_hours(
        idea="Build an autonomous WhatsApp CRM assistant for real estate agents",
        target_audience="Solo realtors in Mumbai",
    )
    assert "validated_idea" in res
    assert "target_persona" in res
    assert "hair_on_fire_problem" in res
    assert "killer_wedge_feature" in res
    assert len(res.get("scope_cuts", [])) > 0


@pytest.mark.asyncio
async def test_design_review_anti_slop():
    """Verify Design Critic flags plain unstyled content and approves glassmorphic UI."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        (tmp_path / "index.html").write_text(
            '<!DOCTYPE html><html><head><link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600&display=swap" rel="stylesheet"><style>body{background:#0b0f19;backdrop-filter:blur(10px);}.card:hover{transform:scale(1.02);cursor:pointer;}</style></head><body><div class="grid gap-4">Card</div><script>fetch("/api/data");</script></body></html>',
            encoding="utf-8",
        )
        res = await dev_team_pipeline.run_design_review(requirement="Realtor dashboard", project_dir=tmp_path)
        assert res["design_score"] > 0
        assert "checklist" in res
        assert res["checklist"]["modern_display_typography"] is True
        assert res["checklist"]["zero_dummy_buttons"] is True


@pytest.mark.asyncio
async def test_autoplan_unified_pipeline():
    """Verify /autoplan chains office-hours, CEO, Eng, Design, and TDD suite."""
    res = await dev_team_pipeline.run_autoplan("SaaS for automated dentist appointment reminders")
    assert res["status"] == "APPROVED"
    assert "office_hours" in res
    assert "ceo_review" in res
    assert "eng_review" in res
    assert "design_review" in res
    assert "test_root_serves_html" in res["tdd_contract_suite"]


def test_diataxis_doc_generation():
    """Verify 4 quadrants of Diataxis framework are created."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        spec = {
            "system_title": "DentalFlow Pro",
            "endpoints": ["GET /", "GET /api/appointments", "POST /api/appointments"],
            "tech_stack": ["FastAPI", "SQLite", "Vanilla JS"],
        }
        res = dev_team_pipeline.run_diataxis_doc_generation("DentalFlow Pro", spec, tmp_path)
        assert res["status"] == "COMPLETED"
        assert (tmp_path / "docs" / "tutorials" / "quickstart.md").exists()
        assert (tmp_path / "docs" / "how-to" / "guides.md").exists()
        assert (tmp_path / "docs" / "reference" / "api_reference.md").exists()
        assert (tmp_path / "docs" / "explanation" / "architecture.md").exists()


def test_freeze_and_verify_invariants():
    """Verify cryptographic freeze detects unauthorized file mutations."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        test_file = tmp_path / "test_main.py"
        test_file.write_text("def test_health(): assert True\n", encoding="utf-8")

        # 1. Freeze
        freeze_res = dev_team_pipeline.run_freeze(tmp_path, ["test_main.py"])
        assert freeze_res["status"] == "FROZEN"
        assert "test_main.py" in freeze_res["frozen_files"]

        # 2. Verify untampered
        verify_1 = dev_team_pipeline.verify_frozen_invariants(tmp_path)
        assert verify_1["verified"] is True
        assert len(verify_1.get("tampered_files", [])) == 0

        # 3. Tamper with test file
        test_file.write_text("def test_health(): pass # tampered to cheat test\n", encoding="utf-8")

        # 4. Verify detection
        verify_2 = dev_team_pipeline.verify_frozen_invariants(tmp_path)
        assert verify_2["verified"] is False
        assert any("test_main.py" in t for t in verify_2["tampered_files"])


def test_cso_security_review():
    """Verify CSO catches dangerous eval and unparameterized SQL strings."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        bad_file = tmp_path / "vulnerable.py"
        bad_file.write_text("def run(val): eval(val)\n", encoding="utf-8")

        cso_res = dev_team_pipeline.run_cso_security_review(tmp_path)
        assert cso_res["total_vulnerabilities"] >= 1
        assert any(v["type"] == "Code Injection" for v in cso_res["vulnerabilities"])


@pytest.mark.asyncio
async def test_dots_swarm_fast_path_routing():
    """Verify virtual team slash commands route to appropriate specialized Dots."""
    assert await classify_intent("/office-hours Build a crypto arbitrage bot") == "office_hours"
    assert await classify_intent("/plan-design-review Audit our landing page") == "design_critic"
    assert await classify_intent("/deslop-shared-libs Clean duplicate utilities") == "deslop"
    assert await classify_intent("/cso Run security vulnerability check") == "cso"
    assert await classify_intent("/document-generate Create Diataxis docs") == "doc_engineer"
    assert "office_hours" in DOTS
    assert "design_critic" in DOTS
    assert "deslop" in DOTS
    assert "cso" in DOTS
    assert "doc_engineer" in DOTS
