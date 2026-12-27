"""Unslop Blocks — Anti-AI-Slop 9-Pass UI Transformation Blocks.

Implements three AutoGPT-style Blocks that expose the unslop engine to the
Dots multi-agent swarm:

  - UnslopAuditBlock     (id: unslop_audit)   : Detects slop signs, sets severity
  - UnslopFixBlock       (id: unslop_fix)      : Runs 9-pass transformation
  - UnslopStoryBlock     (id: unslop_story)    : Generates morphing story HTML

Credit: unslop by Damir Sokolovsky (@heydamir) — CC BY 4.0
        https://github.com/heydamir/unslop
"""
from __future__ import annotations

import logging
from typing import Any, ClassVar, Optional, Type

from pydantic import Field

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)
from app.services.web_design.skills.unslop_engine import (
    ATTRIBUTION,
    CHECKLIST_ITEMS,
    MOTION,
    NEUTRAL_RAMPS,
    SPACING_SCALE,
    SlopAudit,
    SlopSign,
    UnslopDirection,
    UnslopResult,
    build_direction,
    detect_slop_signs,
    evaluate_checklist,
    run_full_unslop,
)

logger = logging.getLogger("unslop_blocks")


# ---------------------------------------------------------------------------
# BLOCK 1: UNSLOP AUDIT
# ---------------------------------------------------------------------------


class UnslopAuditInput(BlockInput):
    html: str = Field(..., description="HTML markup of the UI to audit for AI slop signs")
    product_name: str = Field(
        default="Product",
        description="Name of the product — used to derive the 5-line direction",
    )


class UnslopAuditOutput(BlockOutput):
    severity: str = Field(
        default="none",
        description="'none' | 'light' | 'heavy' — how much slop was found",
    )
    sign_count: int = Field(default=0, description="Total number of slop signs detected")
    categories_hit: list[str] = Field(
        default_factory=list,
        description="Which slop categories were triggered",
    )
    signs: list[dict[str, str]] = Field(
        default_factory=list,
        description="List of detected signs: {category, description, location_hint}",
    )
    recommendation: str = Field(default="", description="What to do next based on severity")
    direction: dict[str, str] = Field(
        default_factory=dict,
        description="5-line product direction: product/character/world/moments/signature",
    )
    attribution: str = Field(default=ATTRIBUTION)


@register_block
class UnslopAuditBlock(Block):
    id: ClassVar[str] = "unslop_audit"
    name: ClassVar[str] = "Unslop — Audit AI Slop Signs"
    description: ClassVar[str] = (
        "Detects all 7 categories of AI UI slop (surfaces/color, type, icons, spacing, copy, "
        "motion, components) using the unslop signs.md reference patterns. "
        "Returns severity (none/light/heavy), a list of detected signs with location hints, "
        "and a 5-line product direction derived from the HTML content. "
        "Credit: unslop by Damir Sokolovsky (@heydamir) CC BY 4.0."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = UnslopAuditInput
    output_schema: ClassVar[Type[BlockOutput]] = UnslopAuditOutput

    async def run(self, input_data: UnslopAuditInput) -> UnslopAuditOutput:
        audit: SlopAudit = detect_slop_signs(input_data.html)
        direction: UnslopDirection = build_direction(input_data.product_name, input_data.html)

        signs_serialized: list[dict[str, str]] = [
            {
                "category": s.category,
                "description": s.description,
                "location_hint": s.location_hint,
            }
            for s in audit.signs
        ]

        direction_dict: dict[str, str] = {
            "product": direction.product,
            "character": direction.character,
            "world": direction.world,
            "moments": direction.moments,
            "signature": direction.signature,
            "ramp": direction.ramp,
            "accent": direction.accent,
            "type_family": direction.type_family,
        }

        logger.info(
            "unslop_audit: product=%s severity=%s signs=%d",
            input_data.product_name,
            audit.severity,
            audit.sign_count,
        )

        return UnslopAuditOutput(
            severity=audit.severity,
            sign_count=audit.sign_count,
            categories_hit=audit.categories_hit,
            signs=signs_serialized,
            recommendation=audit.recommendation,
            direction=direction_dict,
        )

    def test_input(self) -> UnslopAuditInput:
        return UnslopAuditInput(
            html=(
                "<div class='from-violet to-blue gradient-text font-black animate-pulse'>"
                "🚀 Welcome back, Mohd! Supercharge your workflow! ✨ "
                "<span class='tracking-widest uppercase'>DASHBOARD</span>"
                "<div class='shadow-[0_0_20px_rgba(139,92,246,0.5)]'>card</div>"
                "</div>"
            ),
            product_name="FALTU AI",
        )


# ---------------------------------------------------------------------------
# BLOCK 2: UNSLOP FIX
# ---------------------------------------------------------------------------


class UnslopFixInput(BlockInput):
    html: str = Field(..., description="HTML markup to transform")
    product_name: str = Field(default="Product", description="Product name for direction building")
    passes: Optional[list[str]] = Field(
        default=None,
        description=(
            "Subset of passes to run: spacing|color|icons|copy|type|layout|details|visuals|motion. "
            "If None, all 9 passes run in order."
        ),
    )
    direction_override: Optional[dict[str, str]] = Field(
        default=None,
        description="Override the auto-derived direction with custom values",
    )


class UnslopFixOutput(BlockOutput):
    unslopped_html: str = Field(default="", description="Transformed HTML after all passes")
    pass_log: dict[str, str] = Field(
        default_factory=dict,
        description="Per-pass change description",
    )
    checklist: list[dict[str, Any]] = Field(
        default_factory=list,
        description="15-item checklist results: {description, passed, note}",
    )
    checklist_pass_count: int = Field(default=0, description="Number of checklist items that passed")
    severity_before: str = Field(default="", description="Slop severity before transformation")
    sign_count_before: int = Field(default=0, description="Number of slop signs before transformation")
    attribution: str = Field(default=ATTRIBUTION)


@register_block
class UnslopFixBlock(Block):
    id: ClassVar[str] = "unslop_fix"
    name: ClassVar[str] = "Unslop — 9-Pass AI Slop Removal"
    description: ClassVar[str] = (
        "Applies the full 9-pass unslop transformation (Spacing → Color → Icons → Copy → Type → "
        "Layout → Details → Visuals → Motion) to remove AI UI slop and make the interface look "
        "deliberately designed. Returns the cleaned HTML, a per-pass change log, and the evaluated "
        "15-item unslop checklist. "
        "Credit: unslop by Damir Sokolovsky (@heydamir) CC BY 4.0."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = UnslopFixInput
    output_schema: ClassVar[Type[BlockOutput]] = UnslopFixOutput

    async def run(self, input_data: UnslopFixInput) -> UnslopFixOutput:
        result: UnslopResult = run_full_unslop(
            html=input_data.html,
            product_name=input_data.product_name,
            passes=input_data.passes,
        )

        # Apply direction override if provided
        if input_data.direction_override:
            override = input_data.direction_override
            result.direction.product = override.get("product", result.direction.product)
            result.direction.character = override.get("character", result.direction.character)
            result.direction.world = override.get("world", result.direction.world)
            result.direction.moments = override.get("moments", result.direction.moments)
            result.direction.signature = override.get("signature", result.direction.signature)
            result.direction.accent = override.get("accent", result.direction.accent)
            result.direction.ramp = override.get("ramp", result.direction.ramp)
            # Re-evaluate checklist with overridden direction
            result.checklist = evaluate_checklist(
                result.unslopped_html, result.direction, result.audit
            )

        checklist_serialized: list[dict[str, Any]] = [
            {"description": c.description, "passed": c.passed, "note": c.note}
            for c in result.checklist
        ]
        pass_count = sum(1 for c in result.checklist if c.passed)

        logger.info(
            "unslop_fix: product=%s severity_before=%s checklist_pass=%d/15",
            input_data.product_name,
            result.audit.severity,
            pass_count,
        )

        return UnslopFixOutput(
            unslopped_html=result.unslopped_html,
            pass_log=result.pass_log,
            checklist=checklist_serialized,
            checklist_pass_count=pass_count,
            severity_before=result.audit.severity,
            sign_count_before=result.audit.sign_count,
        )

    def test_input(self) -> UnslopFixInput:
        return UnslopFixInput(
            html=(
                "<!DOCTYPE html><html><head><title>Test</title></head><body>"
                "<div class='from-violet to-blue animate-pulse font-black tracking-widest uppercase'>"
                "🚀 Welcome back! Supercharge your workflow! ✨"
                "<div class='shadow-[0_0_20px_rgba(139,92,246,0.5)] mt-[13px]'>Card</div>"
                "</div></body></html>"
            ),
            product_name="FALTU AI",
        )


# ---------------------------------------------------------------------------
# BLOCK 3: UNSLOP STORY
# ---------------------------------------------------------------------------


class UnslopStoryInput(BlockInput):
    original_html: str = Field(..., description="Original (slopped) HTML — becomes step 0")
    unslopped_html: str = Field(..., description="Final transformed HTML")
    product_name: str = Field(default="Product", description="Product name for attribution")
    steps: list[str] = Field(
        default_factory=lambda: ["Spacing", "Color and icons", "Type and copy", "Details"],
        description="Step names for the morphing story (3–5 steps). Include 'Spacing' to show measurements, 'Details' for radius outlines.",
    )
    frame_x: int = Field(default=0, description="Camera crop X offset in page pixels")
    frame_y: int = Field(default=0, description="Camera crop Y offset in page pixels")
    frame_width: int = Field(default=960, description="Camera crop width in page pixels")


class UnslopStoryOutput(BlockOutput):
    story_html: str = Field(
        default="",
        description="Standalone story.html with CSS morphing steps, swap elements, and redline measurements",
    )
    step_count: int = Field(default=0)
    attribution: str = Field(default=ATTRIBUTION)


@register_block
class UnslopStoryBlock(Block):
    id: ClassVar[str] = "unslop_story"
    name: ClassVar[str] = "Unslop — Generate Morphing Story HTML"
    description: ClassVar[str] = (
        "Generates a self-morphing story.html that animates the before→after transformation "
        "step by step, with CSS-only transitions (no structural changes), red redlines on slop, "
        "and step-by-step CSS classes (.s1, .s2, ...). Ready for ffmpeg story video rendering. "
        "Credit: unslop by Damir Sokolovsky (@heydamir) CC BY 4.0."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = UnslopStoryInput
    output_schema: ClassVar[Type[BlockOutput]] = UnslopStoryOutput

    async def run(self, input_data: UnslopStoryInput) -> UnslopStoryOutput:
        steps = input_data.steps or ["Spacing", "Color and icons", "Type and copy", "Details"]
        step_count = len(steps)
        steps_meta = ", ".join(steps)
        easing = MOTION["easing"]
        ramp = NEUTRAL_RAMPS["graphite_dark"]

        # Build per-step CSS blocks
        step_css_blocks: list[str] = []
        for i, step_name in enumerate(steps, start=1):
            s = f".s{i}"
            if "spacing" in step_name.lower():
                css = (
                    f"{s} * {{ transition: padding {MOTION['entrance_ms']}ms {easing}, "
                    f"margin {MOTION['entrance_ms']}ms {easing}, gap {MOTION['entrance_ms']}ms {easing}; }}\n"
                    f"{s} .card {{ padding: 24px; }}\n"
                    f"{s} .hero {{ padding: 96px 32px; }}\n"
                )
            elif "color" in step_name.lower() or "icon" in step_name.lower():
                css = (
                    f"{s} body {{ background-color: {ramp['page']}; color: {ramp['primary_text']}; "
                    f"transition: background-color {MOTION['entrance_ms']}ms {easing}, "
                    f"color {MOTION['entrance_ms']}ms {easing}; }}\n"
                    f"{s} .gradient-text {{ background: none; -webkit-text-fill-color: unset; color: {ramp['primary_text']}; }}\n"
                    f"{s} .glow {{ box-shadow: none; transition: box-shadow {MOTION['entrance_ms']}ms {easing}; }}\n"
                )
            elif "type" in step_name.lower() or "copy" in step_name.lower():
                css = (
                    f"{s} h1, {s} h2, {s} .hero-title {{ font-weight: 450; letter-spacing: -0.02em; "
                    f"transition: font-weight {MOTION['entrance_ms']}ms {easing}, letter-spacing {MOTION['entrance_ms']}ms {easing}; }}\n"
                    f"{s} .uppercase-label {{ text-transform: none; letter-spacing: 0; }}\n"
                )
            else:  # Details / Motion / Layout
                css = (
                    f"{s} .pill-badge {{ border-radius: 9px; transition: border-radius {MOTION['entrance_ms']}ms {easing}; }}\n"
                    f"{s} .animate-pulse, {s} .animate-ping {{ animation: none; }}\n"
                    f"{s} .transition-all {{ transition: color {MOTION['hover_ms']}ms {easing}, "
                    f"background {MOTION['hover_ms']}ms {easing}; }}\n"
                )
            step_css_blocks.append(f"/* Step {i}: {step_name} */\n{css}")

        combined_step_css = "\n".join(step_css_blocks)

        # Build the story HTML wrapper
        story_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="unslop-steps" content="{steps_meta}">
<meta name="unslop-frame" content="{input_data.frame_x} {input_data.frame_y} {input_data.frame_width}">
<title>Unslop Story — {input_data.product_name}</title>
<style>
/* ── Unslop Story Engine ── */
:root {{
  --ease: {easing};
  --duration: {MOTION['entrance_ms']}ms;
  --stagger: {MOTION['stagger_ms']}ms;
}}

/* Step 0: Original (slopped) state — no classes */
/* Steps add up: .s3 also has .s1 and .s2 rules */

{combined_step_css}

/* Swap elements: blur out old, roll in new */
.swap {{ position: relative; display: inline-block; }}
.swap .from, .swap .to {{ display: block; }}
.swap .to {{ position: absolute; top: 0; left: 0; opacity: 0; filter: blur(4px); }}

/* Activated by JS step advancement */
.swap.active .from {{ animation: blur-out var(--duration) var(--ease) forwards; }}
.swap.active .to {{ animation: roll-in var(--duration) var(--ease) forwards; }}

@keyframes blur-out {{
  to {{ opacity: 0; filter: blur(8px); transform: translateY(-4px); }}
}}
@keyframes roll-in {{
  from {{ opacity: 0; filter: blur(4px); transform: translateY(4px); }}
  to {{ opacity: 1; filter: blur(0); transform: translateY(0); }}
}}

/* Redlines */
.slop-mark {{
  outline: 2px solid #ef4444;
  outline-offset: 2px;
  position: relative;
}}
.slop-mark::after {{
  content: attr(data-slop);
  position: absolute;
  top: -22px; left: 0;
  background: #ef4444;
  color: white;
  font: 500 10px/16px 'Geist Mono', monospace;
  padding: 0 6px;
  border-radius: 3px;
  white-space: nowrap;
  pointer-events: none;
  z-index: 999;
}}
</style>
</head>
<body>

<!-- ── STORY CONTENT: original HTML is embedded here ── -->
<!-- The story page shows the original screen at step 0. -->
<!-- JS advances through .s1 → .s2 → ... classes on <body> -->

{input_data.original_html}

<!-- ── STORY CONTROLLER ── -->
<script>
(function () {{
  const steps = {step_count};
  let current = 0;
  let el = document.body;

  function advance() {{
    if (current < steps) {{
      current++;
      el.className = 's' + current;
      // Activate any swaps due at this step
      document.querySelectorAll('.swap[data-at="' + current + '"]').forEach(function(sw) {{
        sw.classList.add('active');
      }});
      // Trigger out/in elements
      document.querySelectorAll('[data-out="' + current + '"]').forEach(function(el) {{
        el.style.display = 'none';
      }});
      document.querySelectorAll('[data-in="' + current + '"]').forEach(function(el) {{
        el.style.opacity = '1';
      }});
    }}
  }}

  // Auto-advance every 2.2s for story rendering
  setInterval(advance, 2200);

  // Also allow click to step manually
  document.addEventListener('click', advance);
}})();
</script>

<!-- {ATTRIBUTION} -->
</body>
</html>"""

        logger.info(
            "unslop_story: product=%s steps=%d frame=%dx%d",
            input_data.product_name,
            step_count,
            input_data.frame_width,
            900,
        )

        return UnslopStoryOutput(
            story_html=story_html,
            step_count=step_count,
        )

    def test_input(self) -> UnslopStoryInput:
        return UnslopStoryInput(
            original_html="<div class='from-violet animate-pulse font-black'>Original</div>",
            unslopped_html="<div style='font-weight:450'>Unslopped</div>",
            product_name="FALTU AI",
            steps=["Spacing", "Color and icons", "Type and copy", "Details"],
        )

