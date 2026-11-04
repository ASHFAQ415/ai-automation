"""Tests for ArchitectDot, Matt Pocock skill loading, and codebase architecture deepening analysis."""
import pytest
from pathlib import Path

from app.services.dots_engine import DOTS, classify_intent, _load_skill_workflow
from app.services.architecture.architecture_analyzer import architecture_analyzer
from app.blocks.architecture_blocks import AnalyzeArchitectureBlock, AnalyzeArchitectureInput


def test_pocock_skills_loaded():
    """Verify that all 6 Matt Pocock skills are installed and loadable by the Dots engine."""
    skills_to_test = [
        "improve-codebase-architecture",
        "codebase-design",
        "domain-modeling",
        "to-tickets",
        "diagnosing-bugs",
        "writing-for-agents",
    ]
    for skill in skills_to_test:
        content = _load_skill_workflow(skill)
        assert content, f"Skill {skill} returned empty content or was not found"
        assert len(content) > 50, f"Skill {skill} content is too short"


def test_architect_dot_registration():
    """Verify that ArchitectDot is properly registered in DOTS."""
    assert "architect" in DOTS
    dot = DOTS["architect"]
    assert "analyze_architecture" in dot.block_ids
    assert "improve-codebase-architecture" in dot.skills
    assert "codebase-design" in dot.skills
    assert "domain-modeling" in dot.skills

    # Also verify PlannerDot and InvestigatorDot extensions
    assert "to-tickets" in DOTS["planner"].skills
    assert "diagnosing-bugs" in DOTS["investigator"].skills


@pytest.mark.asyncio
async def test_slash_routing():
    """Verify slash routing to ArchitectDot and PlannerDot."""
    assert await classify_intent("/improve-architecture") == "architect"
    assert await classify_intent("/architecture") == "architect"
    assert await classify_intent("/codebase-architecture") == "architect"
    assert await classify_intent("/to-tickets") == "planner"


def test_architecture_scan_and_html_generation(tmp_path: Path):
    """Test AST scanning of shallow and deep modules and HTML report generation."""
    # Create sample deep module
    deep_file = tmp_path / "deep_module.py"
    deep_file.write_text(
        """def public_entrypoint(x: int) -> int:
    return _private_helper_1(x) + _private_helper_2(x)

def _private_helper_1(x: int) -> int:
    a = x * 2
    b = a + 5
    return b

def _private_helper_2(x: int) -> int:
    c = x ** 2
    d = c - 10
    return d
""",
        encoding="utf-8",
    )

    # Create sample shallow module (wide interface with thin wrappers)
    shallow_file = tmp_path / "shallow_module.py"
    shallow_file.write_text(
        """def step_a(x): return x + 1
def step_b(x): return x + 2
def step_c(x): return x + 3
def step_d(x): return x + 4
def step_e(x): return x + 5
""",
        encoding="utf-8",
    )

    # 1. Run scan
    scan_res = architecture_analyzer.scan(str(tmp_path))
    assert scan_res["scanned_modules_count"] >= 2
    assert "deepening_candidates" in scan_res
    assert len(scan_res["deepening_candidates"]) > 0

    # 2. Generate HTML report
    report_file = tmp_path / "report.html"
    out_path = architecture_analyzer.generate_html_report(scan_res, output_path=report_file)
    assert out_path.exists()
    html_content = out_path.read_text(encoding="utf-8")
    assert "Codebase Architecture Deepening Report" in html_content
    assert "mermaid" in html_content
    assert "Tailwind" in html_content or "tailwindcss" in html_content


@pytest.mark.asyncio
async def test_analyze_architecture_block(tmp_path: Path):
    """Verify execution of AnalyzeArchitectureBlock."""
    # Write a quick python module
    f = tmp_path / "sample.py"
    f.write_text("def run_sample(): pass\n", encoding="utf-8")

    block = AnalyzeArchitectureBlock()
    res = await block.run(AnalyzeArchitectureInput(target_path=str(tmp_path)))
    assert res.scanned_modules_count >= 1
    assert Path(res.report_html_path).exists()

