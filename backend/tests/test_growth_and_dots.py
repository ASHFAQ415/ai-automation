"""Tests for GrowthDot (SEO, AEO, GA4, Audit, Reddit) and new Dots (GrillDot, FindSkillsDot)."""
import pytest
from pathlib import Path

from app.services.growth.growth_service import growth_service
from app.services.growth.seo_engine import generate_sitemap, generate_robots_txt
from app.services.growth.analytics_engine import inject_ga4_tracking
from app.services.growth.audit_engine import audit_project_html
from app.services.growth.syndication_engine import generate_local_directory_submissions, generate_reddit_aeo_campaign
from app.services.dots_engine import DOTS, classify_intent
from app.services.llm_provider import llm_registry


def test_dots_registration():
    """Verify that growth, grill, and find_skills Dots are registered."""
    assert "growth" in DOTS
    assert "grill" in DOTS
    assert "find_skills" in DOTS

    growth_dot = DOTS["growth"]
    assert "growth_audit" in growth_dot.block_ids
    assert "generate_sitemap" in growth_dot.block_ids
    assert "setup_analytics" in growth_dot.block_ids

    grill_dot = DOTS["grill"]
    assert "grilling" in grill_dot.skills
    assert "grill-me" in grill_dot.skills

    find_dot = DOTS["find_skills"]
    assert "find-skills" in find_dot.skills


@pytest.mark.asyncio
async def test_slash_intent_classification():
    """Verify that slash commands route to the correct Dots."""
    assert await classify_intent("/growth") == "growth"
    assert await classify_intent("/seo") == "growth"
    assert await classify_intent("/audit") == "growth"
    assert await classify_intent("/reddit") == "growth"
    assert await classify_intent("/grill-me") == "grill"
    assert await classify_intent("/find-skills") == "find_skills"


def test_llm_providers_availability():
    """Verify that OpenRouter, Bytez, and Nvidia providers are registered."""
    avail = llm_registry.list_available()
    assert "openrouter" in avail
    assert "bytez" in avail
    assert "nvidia" in avail


def test_growth_suite_execution(tmp_path: Path):
    """Test full Growth Suite generation in an isolated test project directory."""
    # Create sample index.html
    index_file = tmp_path / "index.html"
    index_file.write_text(
        """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Enterprise task management application built with FastAPI.">
    <title>Enterprise Task Management Suite</title>
    <style>@media (max-width: 768px) { body { font-size: 14px; } }</style>
</head>
<body>
    <h1>Enterprise Suite</h1>
    <a href="/dashboard">Dashboard</a>
    <a href="#">Dead Link</a>
    <form id="contact-form" action="/api/submit">
        <input type="text" name="email" id="email" placeholder="Email">
        <button type="submit" id="submit-btn">Submit</button>
    </form>
</body>
</html>""",
        encoding="utf-8",
    )

    # 1. Test SEO generation
    sitemap = generate_sitemap(tmp_path, "https://my-saas.com")
    assert sitemap.exists()
    sitemap_content = sitemap.read_text(encoding="utf-8")
    assert "<loc>https://my-saas.com/</loc>" in sitemap_content

    robots = generate_robots_txt(tmp_path, "https://my-saas.com")
    assert robots.exists()
    robots_content = robots.read_text(encoding="utf-8")
    assert "User-agent: GPTBot" in robots_content
    assert "User-agent: PerplexityBot" in robots_content
    assert "Sitemap: https://my-saas.com/sitemap.xml" in robots_content

    # 2. Test GA4 injection
    injected = inject_ga4_tracking(tmp_path, "G-TEST123456")
    assert injected is True
    updated_html = index_file.read_text(encoding="utf-8")
    assert "googletagmanager.com/gtag/js?id=G-TEST123456" in updated_html
    assert "lead_form_submit" in updated_html

    # 3. Test Audit Engine
    audit_res = audit_project_html(tmp_path)
    assert "overall_score" in audit_res
    assert audit_res["overall_score"] > 60
    assert audit_res["categories"]["mobile_responsiveness"]["score"] >= 80

    # 4. Test Syndication (Local directory + Reddit/AEO)
    dir_packet = generate_local_directory_submissions(tmp_path, {"name": "TaskFlow AI"})
    assert dir_packet.exists()
    assert (tmp_path / "growth" / "directory_submissions.json").exists()

    reddit_packet = generate_reddit_aeo_campaign(tmp_path, {"name": "TaskFlow AI"})
    assert reddit_packet.exists()
    reddit_content = reddit_packet.read_text(encoding="utf-8")
    assert "Answer Engine Optimization" in reddit_content
    assert "r/webdev" in reddit_content

    # 5. Test Full Orchestrator
    full_res = growth_service.run_full_growth_suite(str(tmp_path), base_url="https://taskflow.ai")
    assert full_res["status"] == "COMPLETED"
    assert full_res["audit"]["status"] in ("PASS", "WARN")
