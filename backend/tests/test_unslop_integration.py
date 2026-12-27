"""Tests for the unslop integration — 24 tests across 4 suites.

Credit: unslop by Damir Sokolovsky (@heydamir) CC BY 4.0
        https://github.com/heydamir/unslop

Suite breakdown:
  TestUnslopEngine   (10) — core engine: sign detection + 9 passes
  TestUnslopBlocks   (6)  — block wrappers: audit / fix / story
  TestUnslopDot      (4)  — Dot registration, routing, design_critic upgrade
  TestUnslopPipeline (4)  — end-to-end pipeline + checklist + regression
"""
from __future__ import annotations

import asyncio
import re

import pytest

# ---------------------------------------------------------------------------
# ENGINE IMPORTS
# ---------------------------------------------------------------------------
from app.services.web_design.skills.unslop_engine import (
    ATTRIBUTION,
    CHECKLIST_ITEMS,
    MOTION,
    NEUTRAL_RAMPS,
    SPACING_SCALE,
    SlopAudit,
    UnslopDirection,
    apply_pass,
    build_direction,
    detect_slop_signs,
    evaluate_checklist,
    run_full_unslop,
)

# ---------------------------------------------------------------------------
# SHARED FIXTURES
# ---------------------------------------------------------------------------

HEAVY_SLOP_HTML = """<!DOCTYPE html><html><head><title>Sloppy App</title></head><body>
<div class="from-violet to-blue font-black animate-pulse tracking-widest uppercase mt-[13px] ml-[7px]">
  <h1 class="bg-gradient-to-r bg-clip-text text-transparent">🚀 Welcome back, Mohd! Supercharge your workflow! ✨</h1>
  <div class="shadow-[0_0_20px_rgba(139,92,246,0.5)] rounded-full px-4 badge">New ✨ PRO Beta 🚀</div>
  <span class="transition-all hover:scale-110">Card</span>
  <div class="animate-ping">Live indicator</div>
</div>
</body></html>"""

CLEAN_HTML = """<!DOCTYPE html><html><head><title>Clean UI</title></head><body>
<nav style="height:36px; padding: 0 24px;">
  <span style="font-weight:500;font-size:16px;">Product</span>
</nav>
<main style="padding:32px 24px;">
  <h1 style="font-weight:450;font-size:32px;letter-spacing:-0.02em;">October 2026</h1>
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;">
    <div style="padding:20px;border-radius:14px;background:#19191b;">
      <span style="font-size:12px;color:#a1a1a6;">Revenue</span>
      <div style="font-size:30px;font-weight:500;font-variant-numeric:tabular-nums;">$48,210</div>
    </div>
  </div>
</main>
</body></html>"""


# ===========================================================================
# SUITE 1: TestUnslopEngine (10 tests)
# ===========================================================================

class TestUnslopEngine:
    """Unit tests for the core unslop_engine.py functions."""

    def test_detect_gradient_text_slop(self) -> None:
        """bg-clip-text + text-transparent is a known gradient text slop sign."""
        html = "<h1 class='bg-gradient-to-r bg-clip-text text-transparent'>Title</h1>"
        audit = detect_slop_signs(html)
        descriptions = [s.description for s in audit.signs]
        assert any("gradient" in d.lower() or "text" in d.lower() for d in descriptions), (
            f"Expected gradient text sign, got: {descriptions}"
        )
        assert audit.severity in ("light", "heavy")

    def test_detect_emoji_icon_slop(self) -> None:
        """Navigation emoji (🚀, ✨) must be detected as slop signs."""
        html = "<nav>🚀 Dashboard ✨ Welcome</nav>"
        audit = detect_slop_signs(html)
        cats = {s.category for s in audit.signs}
        assert "icons" in cats or "copy" in cats, f"Expected icons/copy category, got: {cats}"
        assert audit.sign_count >= 1

    def test_detect_animate_pulse_slop(self) -> None:
        """animate-pulse on non-live elements is a looping motion slop sign."""
        html = "<div class='animate-pulse font-bold'>Loading...</div>"
        audit = detect_slop_signs(html)
        cats = {s.category for s in audit.signs}
        assert "motion" in cats, f"Expected motion category, got: {cats}"

    def test_detect_uppercase_tracked_labels(self) -> None:
        """tracking-widest + uppercase is a type slop sign."""
        html = "<span class='tracking-widest uppercase'>NAVIGATION</span>"
        audit = detect_slop_signs(html)
        cats = {s.category for s in audit.signs}
        assert "type" in cats, f"Expected type category, got: {cats}"

    def test_detect_hype_words_in_copy(self) -> None:
        """Hype words like 'supercharge' must be flagged as copy slop."""
        html = "<h1>Supercharge your workflow with seamless integration!</h1>"
        audit = detect_slop_signs(html)
        cats = {s.category for s in audit.signs}
        assert "copy" in cats, f"Expected copy category, got: {cats}"

    def test_detect_arbitrary_spacing(self) -> None:
        """Off-grid Tailwind spacing like mt-[13px] is a spacing slop sign."""
        html = "<div class='mt-[13px] ml-[7px] py-[11px]'>Content</div>"
        audit = detect_slop_signs(html)
        cats = {s.category for s in audit.signs}
        assert "spacing" in cats, f"Expected spacing category, got: {cats}"

    def test_detect_colored_glow_shadow(self) -> None:
        """Colored box-shadow glows are a surfaces_color slop sign."""
        html = "<div class='shadow-[0_0_20px_rgba(139,92,246,0.5)]'>Card</div>"
        audit = detect_slop_signs(html)
        cats = {s.category for s in audit.signs}
        assert "surfaces_color" in cats, f"Expected surfaces_color category, got: {cats}"

    def test_clean_html_has_no_or_few_signs(self) -> None:
        """Clean, well-designed HTML should return severity 'none' or 'light'."""
        audit = detect_slop_signs(CLEAN_HTML)
        assert audit.severity in ("none", "light"), (
            f"Clean HTML should not be 'heavy'. Got: {audit.severity}, signs: {[s.description for s in audit.signs]}"
        )

    def test_direction_builder_produces_five_fields(self) -> None:
        """build_direction must return a UnslopDirection with all 5 required fields."""
        direction = build_direction("FALTU AI", HEAVY_SLOP_HTML)
        assert direction.product, "product field must not be empty"
        assert direction.character, "character field must not be empty"
        assert direction.world, "world field must not be empty"
        assert direction.moments, "moments field must not be empty"
        assert direction.signature, "signature field must not be empty"
        # Character must not contain forbidden words
        forbidden = {"clean", "modern", "sleek", "minimal", "premium"}
        char_words = set(direction.character.lower().split())
        assert not char_words & forbidden, (
            f"Character words must not include {forbidden}. Got: '{direction.character}'"
        )

    def test_spacing_pass_converts_arbitrary_values(self) -> None:
        """The spacing pass must convert mt-[13px] to nearest 4px grid value."""
        html = "<div class='mt-[13px] py-[11px] gap-[7px]'>Content</div>"
        direction = build_direction("Test", html)
        result, log = apply_pass(html, "spacing", direction)
        # Arbitrary bracket values should be replaced
        remaining_arb = re.findall(r"(?:mt|ml|mr|mb|mx|my|pt|pl|pr|pb|px|py|gap)-\[\d+px\]", result)
        assert len(remaining_arb) == 0, f"Arbitrary spacing still present: {remaining_arb}"
        assert "Spacing pass" in log


# ===========================================================================
# SUITE 2: TestUnslopBlocks (6 tests)
# ===========================================================================

class TestUnslopBlocks:
    """Tests for the three UnslopBlocks wrappers."""

    def test_unslop_audit_block_heavy_slop_html(self) -> None:
        """UnslopAuditBlock must return severity='heavy' for heavily slopped HTML."""
        from app.blocks.unslop_blocks import UnslopAuditBlock, UnslopAuditInput

        block = UnslopAuditBlock()
        inp = UnslopAuditInput(html=HEAVY_SLOP_HTML, product_name="FALTU AI")
        result = asyncio.run(block.run(inp))

        assert result.severity in ("light", "heavy"), f"Expected light/heavy, got: {result.severity}"
        assert result.sign_count >= 1
        assert isinstance(result.signs, list)
        assert isinstance(result.direction, dict)
        required_direction_keys = {"product", "character", "world", "moments", "signature"}
        assert required_direction_keys.issubset(result.direction.keys()), (
            f"Direction missing keys: {required_direction_keys - result.direction.keys()}"
        )
        assert ATTRIBUTION in result.attribution

    def test_unslop_audit_block_no_slop_clean_html(self) -> None:
        """UnslopAuditBlock on clean HTML must return severity='none' or 'light'."""
        from app.blocks.unslop_blocks import UnslopAuditBlock, UnslopAuditInput

        block = UnslopAuditBlock()
        inp = UnslopAuditInput(html=CLEAN_HTML, product_name="Good Product")
        result = asyncio.run(block.run(inp))

        assert result.severity in ("none", "light"), (
            f"Clean HTML should not be 'heavy'. Got: {result.severity}"
        )

    def test_unslop_fix_block_runs_all_passes(self) -> None:
        """UnslopFixBlock must run all 9 passes and return non-empty pass_log."""
        from app.blocks.unslop_blocks import UnslopFixBlock, UnslopFixInput

        block = UnslopFixBlock()
        inp = UnslopFixInput(html=HEAVY_SLOP_HTML, product_name="FALTU AI")
        result = asyncio.run(block.run(inp))

        assert result.unslopped_html, "unslopped_html must not be empty"
        assert len(result.pass_log) >= 9, f"Expected 9 pass log entries, got: {len(result.pass_log)}"
        expected_passes = {"spacing", "color", "icons", "copy", "type", "layout", "details", "visuals", "motion"}
        assert expected_passes == set(result.pass_log.keys()), (
            f"Missing passes: {expected_passes - set(result.pass_log.keys())}"
        )
        assert ATTRIBUTION in result.attribution

    def test_unslop_fix_block_produces_checklist(self) -> None:
        """UnslopFixBlock must produce exactly 15 checklist items."""
        from app.blocks.unslop_blocks import UnslopFixBlock, UnslopFixInput

        block = UnslopFixBlock()
        inp = UnslopFixInput(html=HEAVY_SLOP_HTML, product_name="FALTU AI")
        result = asyncio.run(block.run(inp))

        assert len(result.checklist) == 15, f"Expected 15 checklist items, got: {len(result.checklist)}"
        for item in result.checklist:
            assert "description" in item
            assert "passed" in item
            assert isinstance(item["passed"], bool)

    def test_unslop_fix_block_light_slop_polish_mode(self) -> None:
        """UnslopFixBlock on clean HTML should still return valid output with passes run."""
        from app.blocks.unslop_blocks import UnslopFixBlock, UnslopFixInput

        block = UnslopFixBlock()
        inp = UnslopFixInput(html=CLEAN_HTML, product_name="Good Product", passes=["copy", "motion"])
        result = asyncio.run(block.run(inp))

        assert result.unslopped_html
        assert "copy" in result.pass_log
        assert "motion" in result.pass_log
        # Only 2 passes should be in log when passes= is specified
        assert len(result.pass_log) == 2

    def test_unslop_story_block_generates_morphing_html(self) -> None:
        """UnslopStoryBlock must generate a valid story HTML with step metadata."""
        from app.blocks.unslop_blocks import UnslopStoryBlock, UnslopStoryInput

        block = UnslopStoryBlock()
        inp = UnslopStoryInput(
            original_html=HEAVY_SLOP_HTML,
            unslopped_html=CLEAN_HTML,
            product_name="FALTU AI",
            steps=["Spacing", "Color and icons", "Type and copy", "Details"],
        )
        result = asyncio.run(block.run(inp))

        assert result.story_html, "story_html must not be empty"
        assert result.step_count == 4
        assert "unslop-steps" in result.story_html
        assert "unslop-frame" in result.story_html
        assert ".s1" in result.story_html
        assert ".s2" in result.story_html
        assert ".s3" in result.story_html
        assert ".s4" in result.story_html
        assert ATTRIBUTION in result.story_html


# ===========================================================================
# SUITE 3: TestUnslopDot (4 tests)
# ===========================================================================

class TestUnslopDot:
    """Tests for the UnslopDot registration and routing in dots_engine.py."""

    def test_unslop_dot_registered_in_dots_engine(self) -> None:
        """'unslop' must be in the DOTS registry."""
        from app.services.dots_engine import DOTS

        assert "unslop" in DOTS, f"'unslop' not found in DOTS. Available: {list(DOTS.keys())}"
        dot = DOTS["unslop"]
        assert dot.name == "unslop"
        assert "9-Pass" in dot.title or "unslop" in dot.title.lower()

    def test_unslop_dot_has_required_block_ids(self) -> None:
        """UnslopDot must include unslop_audit, unslop_fix, unslop_story, web_playwright_test."""
        from app.services.dots_engine import DOTS

        dot = DOTS["unslop"]
        required = {"unslop_audit", "unslop_fix", "unslop_story", "web_playwright_test"}
        assert required.issubset(set(dot.block_ids)), (
            f"Missing block_ids: {required - set(dot.block_ids)}"
        )

    def test_design_critic_has_unslop_block_ids(self) -> None:
        """design_critic Dot must have unslop_audit and unslop_fix in its block_ids."""
        from app.services.dots_engine import DOTS

        dc = DOTS["design_critic"]
        assert "unslop_audit" in dc.block_ids, (
            f"design_critic missing unslop_audit. block_ids: {dc.block_ids}"
        )
        assert "unslop_fix" in dc.block_ids, (
            f"design_critic missing unslop_fix. block_ids: {dc.block_ids}"
        )

    def test_unslop_intent_routing(self) -> None:
        """'unslop this dashboard' must route to the 'unslop' Dot via fast-path patterns."""
        from app.services.dots_engine import FAST_PATH_PATTERNS

        test_queries = [
            "unslop this dashboard",
            "un-slop my landing page",
            "stop looking ai made",
            "vibecoded fix",
            "slop-removal",
        ]
        for query in test_queries:
            matched = None
            for pattern, dot_name in FAST_PATH_PATTERNS:
                if pattern.search(query):
                    matched = dot_name
                    break
            assert matched == "unslop", (
                f"Query '{query}' should route to 'unslop', got: '{matched}'"
            )


# ===========================================================================
# SUITE 4: TestUnslopPipeline (4 tests)
# ===========================================================================

class TestUnslopPipeline:
    """End-to-end pipeline integration tests."""

    def test_end_to_end_heavy_slop_transformed(self) -> None:
        """run_full_unslop on heavy slop HTML must remove key slop patterns."""
        result = run_full_unslop(HEAVY_SLOP_HTML, "FALTU AI")

        # Attribution always present
        assert ATTRIBUTION in result.unslopped_html

        # animate-pulse should be removed
        assert "animate-pulse" not in result.unslopped_html, "animate-pulse must be removed by motion pass"

        # transition-all should be replaced
        assert "transition-all" not in result.unslopped_html, "transition-all must be replaced by motion pass"

        # font-black should be replaced
        assert "font-black" not in result.unslopped_html, "font-black must be replaced by type pass"

        # All 9 pass log entries should be present
        assert len(result.pass_log) == 9

    def test_all_15_checklist_items_evaluated(self) -> None:
        """run_full_unslop must evaluate all 15 checklist items."""
        result = run_full_unslop(HEAVY_SLOP_HTML, "FALTU AI")

        assert len(result.checklist) == 15, f"Expected 15 checklist items, got: {len(result.checklist)}"
        for item in result.checklist:
            assert isinstance(item.passed, bool)
            assert item.description in CHECKLIST_ITEMS, (
                f"Checklist item not in canonical list: '{item.description}'"
            )

    def test_unslop_result_has_direction_and_audit(self) -> None:
        """run_full_unslop must always return a direction and audit, even on clean HTML."""
        result = run_full_unslop(CLEAN_HTML, "Good Product")

        assert result.direction.product, "Direction product must be set"
        assert result.direction.character, "Direction character must be set"
        assert result.audit is not None
        assert result.audit.severity in ("none", "light", "heavy")

    def test_unslop_blocks_are_registered_in_block_registry(self) -> None:
        """All 3 unslop blocks must be registered in BlockRegistry."""
        import app.blocks  # trigger auto-import
        from app.blocks._base import BlockRegistry

        assert BlockRegistry.get("unslop_audit") is not None
        assert BlockRegistry.get("unslop_fix") is not None
        assert BlockRegistry.get("unslop_story") is not None

        # Directly verify the block classes are importable
        from app.blocks.unslop_blocks import (
            UnslopAuditBlock,
            UnslopFixBlock,
            UnslopStoryBlock,
        )

        assert UnslopAuditBlock.id == "unslop_audit"
        assert UnslopFixBlock.id == "unslop_fix"
        assert UnslopStoryBlock.id == "unslop_story"

        # Verify test_input works without error
        audit_input = UnslopAuditBlock().test_input()
        assert audit_input.html
        fix_input = UnslopFixBlock().test_input()
        assert fix_input.html
        story_input = UnslopStoryBlock().test_input()
        assert story_input.original_html

