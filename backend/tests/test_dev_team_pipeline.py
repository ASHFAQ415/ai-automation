"""Deterministic Test Suite for the 7-Step Autonomous Dev Team Engine.

Verifies:
1. Context7 Researcher: Version-specific doc caching and prompt context formatting
2. Leadership (gstack): CEO scope challenge and Eng architecture contract review
3. Planner (Superpowers): Test-First (TDD) test suite generation and compilation
4. Reviewer (/code-review): AST static bug hunting and issue severity ranking
5. Cleaner (/simplify): Dead-code and redundancy refactoring
6. QA (/qa): Headless DOM and design verification probe
7. Dots Swarm Routing: Natural language routing to dev team specialist Dots
"""
from __future__ import annotations

import ast
import tempfile
from pathlib import Path
import pytest

from app.services.context7_researcher import context7_researcher
from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.dots_engine import classify_intent


def test_context7_researcher_cache():
    """Verify Context7 provides version-pinned docs for FastAPI, Pydantic, and SQLite."""
    fastapi_docs = context7_researcher.get_library_docs("fastapi")
    assert fastapi_docs is not None
    assert "lifespan" in fastapi_docs.lower()
    assert "0.110+" in fastapi_docs

    pydantic_docs = context7_researcher.get_library_docs("pydantic")
    assert pydantic_docs is not None
    assert "model_dump" in pydantic_docs
    assert "BaseModel" in pydantic_docs

    # Test aggregate stack documentation
    stack_docs = context7_researcher.get_docs_for_stack(["FastAPI", "Pydantic v2", "SQLite WAL", "HTML5"])
    assert "CONTEXT7 VERSION-SPECIFIC DOCUMENTATION" in stack_docs
    assert "lifespan" in stack_docs
    assert "model_dump" in stack_docs
    assert "WAL" in stack_docs


@pytest.mark.asyncio
async def test_leadership_ceo_and_eng_review():
    """Verify CEO scope challenge and Eng architecture contract generation."""
    # CEO Review
    ceo_res = await dev_team_pipeline.run_ceo_review(
        requirement="Build a high-performance school timetable generator with collision detection",
        budget="₹50,000",
    )
    assert "core_value_proposition" in ceo_res
    assert "must_have_features" in ceo_res
    assert isinstance(ceo_res["must_have_features"], list)
    assert len(ceo_res["must_have_features"]) > 0

    # Eng Review
    eng_res = await dev_team_pipeline.run_eng_review(
        requirement="School timetable generator",
        ceo_scope=ceo_res,
    )
    assert "architecture_pattern" in eng_res
    assert "endpoints" in eng_res
    assert any("/api/" in ep for ep in eng_res["endpoints"])


def test_superpowers_tdd_suite_generation():
    """Verify Superpowers generates clean, compilable pytest contract code."""
    eng_spec = {
        "system_title": "Automated Timetable Matrix",
        "endpoints": ["GET /", "GET /api/health", "GET /api/timetable", "POST /api/timetable"],
    }
    test_code = dev_team_pipeline.generate_superpowers_tdd_suite("Timetable Matrix", eng_spec)
    assert "def test_root_serves_html():" in test_code
    assert "def test_health_probe():" in test_code
    assert "test_get_api_timetable" in test_code

    # Verify python syntax compiles cleanly
    tree = ast.parse(test_code)
    assert isinstance(tree, ast.Module)


def test_code_reviewer_and_cleaner():
    """Verify Reviewer catches code flaws and Cleaner refactors redundant formatting."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)

        # 1. Create a flawed python file
        flawed_py = tmp_path / "main.py"
        flawed_py.write_text(
            "import os\n\n\n\n\ndef calculate():\n    try:\n        return 1 + 1\n    except:\n        pass\n   \n",
            encoding="utf-8",
        )

        # 2. Run Reviewer
        review_res = dev_team_pipeline.run_code_review(tmp_path)
        assert review_res["total_issues"] > 0
        assert any("except" in i["message"].lower() for i in review_res["issues"])

        # 3. Run Cleaner
        clean_res = dev_team_pipeline.run_simplify(tmp_path)
        assert clean_res["status"] == "COMPLETED"
        assert "main.py" in clean_res["files_cleaned"]

        # Verify consecutive newlines collapsed
        cleaned_content = flawed_py.read_text(encoding="utf-8")
        assert "\n\n\n\n" not in cleaned_content


def test_qa_live_probe():
    """Verify QA probe verifies semantic HTML5, Outfit typography, and glassmorphism tokens."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)

        # Incomplete HTML should fail QA
        (tmp_path / "index.html").write_text("<h1>Simple unstyled</h1>", encoding="utf-8")
        bad_qa = dev_team_pipeline.run_qa_probe(tmp_path)
        assert bad_qa["passed"] is False

        # Complete Glassmorphic HTML with test_main.py should pass QA
        full_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <title>Enterprise System</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600&display=swap" rel="stylesheet">
    <style>
        body { background: #0b0f19; font-family: 'Outfit', sans-serif; }
        .glass-card { background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(12px); }
    </style>
</head>
<body>
    <div class="glass-card"><h1>Operational Dashboard</h1></div>
    <script>
        document.addEventListener('DOMContentLoaded', () => {
            fetch('/api/health').then(r => r.json());
        });
    </script>
</body>
</html>"""
        (tmp_path / "index.html").write_text(full_html, encoding="utf-8")
        (tmp_path / "test_main.py").write_text("def test_ok(): assert True", encoding="utf-8")

        good_qa = dev_team_pipeline.run_qa_probe(tmp_path)
        assert good_qa["passed"] is True
        assert good_qa["html_structure_valid"] is True
        assert good_qa["has_modern_typography"] is True
        assert good_qa["has_glassmorphic_styling"] is True
        assert good_qa["has_functional_javascript"] is True


@pytest.mark.asyncio
async def test_dev_team_dots_swarm_routing():
    """Verify natural language prompts route accurately to new dev team specialist Dots."""
    routing_eval = [
        ("Superpowers spec plan for the school timetable feature", "planner"),
        ("Use superpowers to test-first plan this deliverable", "planner"),
        ("Use context7 library docs for the FastAPI update", "researcher"),
        ("Lookup documentation for Pydantic v2 using researcher", "researcher"),
        ("Run code-review on the generated repository", "reviewer"),
        ("Review code for potential security or logic issues", "reviewer"),
        ("Simplify redundant code in main.py without changing behavior", "cleaner"),
        ("Clean code and remove duplicate logic with simplifier", "cleaner"),
        ("Leadership ceo-review on this business scope", "leadership"),
        ("Run eng-review to lock system architecture", "leadership"),
    ]

    for utterance, expected_dot in routing_eval:
        matched_dot = await classify_intent(utterance)
        assert matched_dot == expected_dot, f"Utterance '{utterance}' routed to '{matched_dot}', expected '{expected_dot}'"
