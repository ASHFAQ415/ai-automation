"""Verification Test Suite for Autonomous WebDesignDot & UI/UX Architecture Blocks."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.blocks._base import BlockRegistry
from app.blocks.web_design_blocks import (
    WebAuditDesignInput,
    WebDesignSystemInput,
    WebGenerateComponentInput,
    WebGenerateLandingPageInput,
)
from app.services.dots_engine import (
    DOTS,
    classify_intent,
)
from app.services.web_design.engine import (
    audit_web_design,
    generate_design_system,
    generate_landing_page,
    list_available_themes,
)
from main import app


def test_web_design_dot_specification():
    """Verify WebDesignDot is registered in DOTS with required block permissions."""
    assert "web_design" in DOTS, "WebDesignDot must be registered in DOTS"
    dot = DOTS["web_design"]
    assert "WebDesignDot" in dot.title
    assert dot.name == "web_design"

    required_blocks = [
        "web_design_system",
        "web_generate_landing_page",
        "web_audit_design",
        "web_generate_component",
        "web_emil_motion",
        "web_impeccable_audit",
        "web_taste_refine",
        "figma_inspect_design",
        "web_playwright_test",
    ]
    for b_id in required_blocks:
        assert b_id in dot.block_ids, f"Block {b_id} must be in WebDesignDot block_ids"
        assert BlockRegistry.get(b_id) is not None, f"Block {b_id} must be registered in BlockRegistry"


@pytest.mark.asyncio
async def test_web_design_fast_path_routing():
    """Verify natural language user prompts route directly to WebDesignDot."""
    test_queries = [
        ("Design a luxury glassmorphic landing page for my dental clinic", "web_design"),
        ("Generate a modern dark mode website for an AI SaaS", "web_design"),
        ("Create a bento grid UI design for our platform", "web_design"),
        ("Audit the web design and CSS styles of our homepage", "web_design"),
        ("Build a clean frontend design system with custom buttons", "web_design"),
    ]
    for query, expected_dot in test_queries:
        routed = await classify_intent(query)
        assert routed == expected_dot, f"Query '{query}' expected to route to '{expected_dot}' but got '{routed}'"


def test_theme_listing_and_design_system():
    """Verify themes are available and generate_design_system produces valid CSS variables."""
    themes = list_available_themes()
    assert len(themes) >= 4
    theme_ids = [t["id"] for t in themes]
    assert "dark_glassmorphic" in theme_ids
    assert "neon_cyber" in theme_ids
    assert "minimal_luxury" in theme_ids
    assert "clean_light" in theme_ids

    tokens = generate_design_system("dark_glassmorphic")
    assert "--surface-glass" in tokens["css_tokens"]
    assert "--border-glass" in tokens["css_tokens"]
    assert "--primary-gradient" in tokens["css_tokens"]
    assert "Plus Jakarta Sans" in tokens["font_family"]


def test_landing_page_generation_and_audit():
    """Verify landing page generation passes the 10-factor UX/UI rubric."""
    page = generate_landing_page(
        business_name="Solaria Cloud",
        niche="Cloud Automation",
        value_proposition="Autonomous deployment infrastructure.",
        theme="dark_glassmorphic",
    )
    assert "<!DOCTYPE html>" in page["html"]
    assert "Solaria Cloud" in page["html"]

    audit = audit_web_design(page["html"])
    assert audit["score"] >= 85
    assert audit["passed"] is True
    assert len(audit["factors"]) == 10


def test_audit_catches_flaws():
    """Verify the 10-factor audit penalizes poor practices (missing H1, no viewport, etc.)."""
    bad_html = "<div><p>Just a basic unstyled page without structure.</p></div>"
    bad_css = "p { font-size: 12px; }"

    audit = audit_web_design(bad_html, bad_css)
    assert audit["score"] < 60
    assert audit["passed"] is False

    factor_names = [f["name"] for f in audit["factors"] if f["status"] in ("FAIL", "WARN")]
    assert "Heading Structure" in factor_names
    assert "Mobile Responsiveness" in factor_names


@pytest.mark.asyncio
async def test_web_design_blocks():
    """Verify typed Block execution for web design tools."""
    # 1. Design System Block
    sys_block = BlockRegistry.get("web_design_system")
    sys_res = await sys_block.run(WebDesignSystemInput(theme="neon_cyber"))
    assert sys_res.theme == "neon_cyber"
    assert "Space Grotesk" in sys_res.font_family

    # 2. Landing Page Block
    page_block = BlockRegistry.get("web_generate_landing_page")
    page_res = await page_block.run(
        WebGenerateLandingPageInput(
            business_name="Quantum Labs",
            niche="AI Research",
            value_proposition="Pioneering artificial general intelligence.",
        )
    )
    assert "Quantum Labs" in page_res.html

    # 3. Component Generation Block
    comp_block = BlockRegistry.get("web_generate_component")
    comp_res = await comp_block.run(
        WebGenerateComponentInput(
            component_type="bento",
            title="Telemetry Dashboard",
        )
    )
    assert "bento-container" in comp_res.html

    # 4. Audit Block
    audit_block = BlockRegistry.get("web_audit_design")
    audit_res = await audit_block.run(WebAuditDesignInput(html=page_res.html))
    assert audit_res.passed is True
    assert audit_res.score >= 85


@pytest.mark.asyncio
async def test_web_design_api_endpoints():
    """Verify FastAPI REST endpoints for web design generation and audits."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # GET /api/web-design/themes
        t_resp = await ac.get("/api/web-design/themes")
        assert t_resp.status_code == 200
        assert len(t_resp.json()["themes"]) >= 4

        # POST /api/web-design/generate
        g_resp = await ac.post(
            "/api/web-design/generate",
            json={
                "business_name": "Nebula Robotics",
                "niche": "Industrial Automation",
                "value_proposition": "Robotic fleet management.",
            },
        )
        assert g_resp.status_code == 200
        data = g_resp.json()
        assert "Nebula Robotics" in data["html"]
        assert data["audit"]["passed"] is True

        # POST /api/web-design/design-system
        ds_resp = await ac.post("/api/web-design/design-system", json={"theme": "minimal_luxury"})
        assert ds_resp.status_code == 200
        assert "Outfit" in ds_resp.json()["font_family"]

        # POST /api/web-design/component
        c_resp = await ac.post(
            "/api/web-design/component",
            json={"component_type": "pricing", "title": "Enterprise Tier"},
        )
        assert c_resp.status_code == 200
        assert "Enterprise Tier" in c_resp.json()["html"]


def test_emil_motion_craft():
    """Verify Emil Kowalski's motion token injection and anti-transition:all linter."""
    from app.services.web_design.skills.emil_motion import (
        EMIL_MOTION_CSS,
        audit_emil_motion,
        inject_emil_motion,
    )
    # Check tokens exist in EMIL_MOTION_CSS
    assert "--ease-snappy" in EMIL_MOTION_CSS
    assert "--ease-spring" in EMIL_MOTION_CSS
    assert "--duration-micro" in EMIL_MOTION_CSS
    assert "prefers-reduced-motion" in EMIL_MOTION_CSS

    # Check linter catches transition: all
    bad_css = ".card { transition: all 0.3s ease; }"
    audit_bad = audit_emil_motion(bad_css)
    assert audit_bad["passed"] is False
    assert any("transition: all" in w for w in audit_bad["issues"])

    # Check good CSS passes
    good_css = """
    .card { transition: transform 200ms cubic-bezier(0.16, 1, 0.3, 1); will-change: transform; }
    .card:active { transform: scale(0.98); }
    @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
    """
    audit_good = audit_emil_motion(good_css)
    assert audit_good["passed"] is True
    assert audit_good["score"] == 100

    # Check injection adds tokens
    injected = inject_emil_motion("<html><head><style>body { color: red; }</style></head><body></body></html>")
    assert "--ease-snappy" in injected


def test_impeccable_design_audit():
    """Verify Paul Bakaus Impeccable design language audits tracking and whitespace."""
    from app.services.web_design.skills.impeccable import audit_impeccable

    imperfect_html = "<html><body><h1>Hello</h1><div class='card' style='padding: 8px;'>Small</div></body></html>"
    audit_imperfect = audit_impeccable(imperfect_html)
    assert audit_imperfect["score"] < 100

    # Impeccable page with negative display tracking and generous spacing
    impeccable_html = """
    <html>
      <head>
        <style>
          h1 { letter-spacing: -0.025em; line-height: 1.15; }
          .card { padding: 32px; border: 1px solid rgba(255,255,255,0.1); }
          section { padding: 96px 0; }
        </style>
      </head>
      <body>
        <section>
          <h1>Impeccable Systems</h1>
          <div class="card">Generous breathing room</div>
        </section>
      </body>
    </html>
    """
    audit_clean = audit_impeccable(impeccable_html)
    assert audit_clean["grade"] in ("Impeccable A+", "Impeccable A")
    assert audit_clean["score"] >= 80


def test_taste_skill_slop_and_archetypes():
    """Verify Leon's Taste-Skill slop detector and archetype inference."""
    from app.services.web_design.skills.taste import (
        clean_taste_slop,
        detect_taste_slop,
        infer_taste_archetype,
    )

    sloppy_text = "Unlock the power of our game-changer solution and seamlessly integrate in seconds."
    detected = detect_taste_slop(sloppy_text)
    assert "unlock the power of" in detected
    assert "game-changer" in detected
    assert "seamlessly integrate" in detected

    cleaned = clean_taste_slop(sloppy_text)
    assert "unlock the power of" not in cleaned
    assert "game-changer" not in cleaned

    # Archetype inference
    b2b_archetype = infer_taste_archetype("Enterprise Kubernetes orchestration and telemetry")
    assert b2b_archetype["id"] == "developer_infra"

    creative_archetype = infer_taste_archetype("Luxury fashion magazine editorial curation")
    assert creative_archetype["id"] == "minimal_editorial"


@pytest.mark.asyncio
async def test_figma_provider_and_block():
    """Verify Figma REST/MCP mock provider and Figma inspect block."""
    from app.services.figma_provider import MockFigmaProvider
    from app.blocks.web_design_blocks import FigmaInspectDesignBlock, FigmaInspectDesignInput

    provider = MockFigmaProvider()
    token_res = await provider.extract_design_tokens("demo-figma-key")
    assert "--figma-primary" in token_res["tokens"]
    assert "--figma-surface" in token_res["tokens"]
    assert "--figma-radius" in token_res["tokens"]

    # Test Block
    block = FigmaInspectDesignBlock()
    res = await block.run(FigmaInspectDesignInput(file_key="demo-key"))
    assert res.file_name == "Apex UI Design System"
    assert len(res.tokens) >= 5


@pytest.mark.asyncio
async def test_playwright_real_browser():
    """Verify Playwright real-browser headless Chrome testing harness."""
    from app.services.web_design.playwright_tester import run_playwright_test

    clean_html = """<!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>Playwright Test Verified</title>
      <style>
        body { font-family: sans-serif; margin: 0; padding: 20px; box-sizing: border-box; }
        .btn { padding: 10px 20px; background: #6366F1; color: white; border: none; border-radius: 6px; }
      </style>
    </head>
    <body>
      <h1>Test Page</h1>
      <button class="btn">Click Me</button>
    </body>
    </html>"""

    result = await run_playwright_test(html_content=clean_html, capture_screenshot=False)
    assert result["success"] is True
    assert result["passed"] is True
    assert result["title"] == "Playwright Test Verified"
    assert result["interactive_elements"]["buttons"] >= 1
    assert result["has_overflow_bug"] is False
    assert len(result["console_errors"]) == 0


@pytest.mark.asyncio
async def test_web_design_new_skill_endpoints():
    """Verify FastAPI endpoints for Emil motion, Impeccable, Taste, Figma, and Playwright."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # POST /api/web-design/emil-motion with compliant CSS
        em_css = ".btn { transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1); } .btn:active { transform: scale(0.97); } @media (prefers-reduced-motion: reduce) { * { animation: none; } }"
        em_resp = await ac.post("/api/web-design/emil-motion", json={"css": em_css})
        assert em_resp.status_code == 200
        assert em_resp.json()["passed"] is True

        # POST /api/web-design/impeccable-audit
        imp_resp = await ac.post("/api/web-design/impeccable-audit", json={"html": "<h1>Test</h1>"})
        assert imp_resp.status_code == 200
        assert "score" in imp_resp.json()

        # POST /api/web-design/taste-refine
        taste_resp = await ac.post("/api/web-design/taste-refine", json={"html": "Unlock the power of our platform!"})
        assert taste_resp.status_code == 200
        assert "unlock the power of" in taste_resp.json()["audit"]["slop_phrases_found"]

        # POST /api/web-design/figma-tokens
        figma_resp = await ac.post("/api/web-design/figma-tokens", json={"file_key": "test-key"})
        assert figma_resp.status_code == 200
        assert len(figma_resp.json()["tokens"]) >= 4

        # POST /api/web-design/playwright-test
        pw_resp = await ac.post(
            "/api/web-design/playwright-test",
            json={"html": "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width'><title>API Test</title></head><body><h1>OK</h1></body></html>"},
        )
        assert pw_resp.status_code == 200
        assert pw_resp.json()["passed"] is True

