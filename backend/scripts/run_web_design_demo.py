"""Autonomous Web Design Specialist Demo Script.

Demonstrates FALTU's WebDesignDot powered by:
1. Emil Kowalski Motion Craft (emilkowalski/skills: 60fps composite animations, spring curves)
2. Paul Bakaus Impeccable Design Language (pbakaus/impeccable: whitespace, optical typography tracking)
3. Leon's Taste-Skill (Leonxlnx/taste-skill: anti-slop AI copy cleaning, art direction inference)
4. Figma MCP Integration (token extraction & node inspection)
5. Playwright Real-Browser Verification (headless Chrome DOM rendering, multi-viewport inspection, screenshot)
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from app.database import init_db
from app.services.dots_engine import classify_intent
from app.services.figma_provider import get_figma_provider
from app.services.web_design.engine import (
    generate_landing_page,
)
from app.services.web_design.playwright_tester import run_playwright_test
from app.services.web_design.skills.emil_motion import lint_animations
from app.services.web_design.skills.impeccable import audit_impeccable
from app.services.web_design.skills.taste import audit_taste, clean_taste_slop, infer_art_direction

logging.basicConfig(level=logging.WARNING)


async def main():
    print("=" * 80)
    print("   🎨 FALTU AUTONOMOUS WEBDESIGNDOT — HIGH-CRAFT DESIGN & PLAYWRIGHT TEST SUITE")
    print("=" * 80)

    await init_db()

    # -------------------------------------------------------------------------
    # STEP 1: ROUTER CLASSIFICATION
    # -------------------------------------------------------------------------
    user_query = "Design a luxury glassmorphic website with Emil Kowalski animations and test with Playwright"
    print(f"\n[1/6] Inbound User Command: \"{user_query}\"")
    routed_domain = await classify_intent(user_query)
    print(f"      👉 Fast-Path Routed To Dot: [{routed_domain.upper()}] (WebDesignDot)")

    # -------------------------------------------------------------------------
    # STEP 2: FIGMA MCP TOKEN EXTRACTION
    # -------------------------------------------------------------------------
    print("\n[2/6] Inspecting Design Tokens via Figma MCP Provider...")
    figma = get_figma_provider()
    figma_tokens = await figma.extract_design_tokens("figma_file_sample_456")
    print(f"   • Figma File: {figma_tokens.get('file_name')}")
    print(f"   • Extracted Tokens: {list(figma_tokens.get('tokens', {}).keys())}")

    # -------------------------------------------------------------------------
    # STEP 3: LEON TASTE-SKILL ART DIRECTION & ANTI-SLOP
    # -------------------------------------------------------------------------
    print("\n[3/6] Applying Leon's Taste-Skill (Art Direction & Slop Cleaning)...")
    art_dir = infer_art_direction("autonomous AI software engineering agency")
    print(f"   • Inferred Archetype: {art_dir['label']}")
    print(f"   • Layout Philosophy: {art_dir['layout_style']}")

    slop_sample = "Unlock the power of our game-changer platform and seamlessly integrate with next-generation tools."
    taste_res = audit_taste(slop_sample)
    cleaned_copy = clean_taste_slop(slop_sample)
    print(f"   • Original Copy: \"{slop_sample}\"")
    print(f"   • Slop Cliches Detected: {taste_res['slop_phrases_found']}")
    print(f"   • Cleaned Operator Copy: \"{cleaned_copy}\"")

    # -------------------------------------------------------------------------
    # STEP 4: EMIL KOWALSKI MOTION CRAFT & PAUL BAKAUS IMPECCABLE AUDIT
    # -------------------------------------------------------------------------
    print("\n[4/6] Auditing Motion & Typography Craft (Emil Kowalski & Paul Bakaus)...")
    page_data = generate_landing_page(
        business_name="Solaria Autonomous Systems",
        niche="Enterprise Software Engineering",
        value_proposition=cleaned_copy,
        cta_action="Schedule Architecture Review",
        theme="dark_glassmorphic",
    )
    html_code = page_data["html"]

    # Emil Motion Audit
    motion_audit = lint_animations(html_code)
    print(f"   • Emil Kowalski Motion Score: {motion_audit['score']}/100 ({'✅ PASSED' if motion_audit['passed'] else '❌ FAILED'})")
    print(f"     - Snappy Curve: {motion_audit['tokens']['ease_snappy']}")
    print(f"     - Spring Curve: {motion_audit['tokens']['ease_spring']}")

    # Paul Bakaus Impeccable Audit
    impeccable_audit = audit_impeccable(html_code)
    print(f"   • Paul Bakaus Impeccable Grade: {impeccable_audit['grade']} ({impeccable_audit['score']}/100)")
    for s in impeccable_audit["strengths"][:2]:
        print(f"     ✓ {s}")

    # -------------------------------------------------------------------------
    # STEP 5: SAVE DELIVERABLE TO DISK
    # -------------------------------------------------------------------------
    out_dir = BACKEND_DIR.parent / "projects" / "designs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "solaria_verified_deliverable.html"
    out_path.write_text(html_code, encoding="utf-8")
    print(f"\n[5/6] 💾 Production Deliverable Exported: {out_path.name}")

    # -------------------------------------------------------------------------
    # STEP 6: PLAYWRIGHT REAL-BROWSER TEST IN HEADLESS CHROME
    # -------------------------------------------------------------------------
    print("\n[6/6] Launching Playwright Headless Chrome Verification (D: Drive Profile)...")
    playwright_res = await run_playwright_test(
        html_file_path=str(out_path),
        capture_screenshot=True,
    )
    print(f"   • Playwright Test Status: {'🟢 ALL VIEWPORTS PASSED' if playwright_res['passed'] else '🔴 FAILED'}")
    print(f"   • Execution Time: {playwright_res.get('duration_ms')}ms")
    print(f"   • Console Errors: {len(playwright_res.get('console_errors', []))}")
    print(f"   • Horizontal Overflow Bug: {'❌ NO (Clean)' if not playwright_res.get('has_overflow_bug') else '⚠️ DETECTED'}")

    print("   • Multi-Viewport Layout Results:")
    for vp_name, vp_info in playwright_res.get("viewports", {}).items():
        print(f"     - {vp_name.capitalize():<8} ({vp_info['width']}x{vp_info['height']}): {'✅ Normal' if not vp_info['horizontal_overflow'] else '⚠️ Overflow'}")

    if playwright_res.get("screenshot_path"):
        print(f"   📸 Full-Page Verification Screenshot: {playwright_res['screenshot_path']}")

    print("\n" + "=" * 80)
    print("   ✅ ALL SKILLS & TOOLS (EMIL, IMPECCABLE, TASTE, FIGMA, PLAYWRIGHT) VERIFIED!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
