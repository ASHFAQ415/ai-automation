"""Web Design & UI/UX Architecture Blocks for Hermes Swarm.

Implements typed AutoGPT-style Blocks for autonomous frontend and website design:
- WebDesignSystemBlock: Generates complete CSS variable design systems and glassmorphic tokens
- WebGenerateLandingPageBlock: Scaffolds responsive, high-converting glassmorphic landing pages
- WebAuditDesignBlock: 10-Factor 100-Point UX/UI Design Rubric Auditor
- WebGenerateComponentBlock: Generates isolated, reusable modern UI components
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
from app.services.web_design.engine import (
    audit_web_design,
    generate_design_system,
    generate_landing_page,
    generate_ui_component,
)
from app.services.web_design.skills.emil_motion import (
    inject_emil_motion_system,
    lint_animations,
)
from app.services.web_design.skills.impeccable import (
    audit_impeccable,
)
from app.services.web_design.skills.taste import (
    audit_taste,
    clean_taste_slop,
    infer_art_direction,
)
from app.services.figma_provider import get_figma_provider
from app.services.web_design.playwright_tester import run_playwright_test

logger = logging.getLogger("web_design_blocks")


# ==============================================================================
# 1. DESIGN SYSTEM GENERATOR BLOCK
# ==============================================================================

class WebDesignSystemInput(BlockInput):
    theme: str = Field(
        default="dark_glassmorphic",
        description="Theme: 'dark_glassmorphic', 'neon_cyber', 'minimal_luxury', or 'clean_light'",
    )


class WebDesignSystemOutput(BlockOutput):
    theme: str = Field(default="")
    font_family: str = Field(default="")
    colors: dict[str, str] = Field(default_factory=dict)
    css_tokens: str = Field(default="")


@register_block
class WebDesignSystemBlock(Block):
    id: ClassVar[str] = "web_design_system"
    name: ClassVar[str] = "Generate CSS Design System"
    description: ClassVar[str] = (
        "Generates a complete modern CSS design system with HSL variables, typography imports, "
        "glassmorphism classes, hover micro-animations, and responsive layout utilities."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = WebDesignSystemInput
    output_schema: ClassVar[Type[BlockOutput]] = WebDesignSystemOutput

    async def run(self, input_data: WebDesignSystemInput) -> WebDesignSystemOutput:
        res = generate_design_system(theme_name=input_data.theme)
        return WebDesignSystemOutput(**res)

    def test_input(self) -> WebDesignSystemInput:
        return WebDesignSystemInput(theme="dark_glassmorphic")


# ==============================================================================
# 2. LANDING PAGE GENERATION BLOCK
# ==============================================================================

class WebGenerateLandingPageInput(BlockInput):
    business_name: str = Field(..., description="Business or platform name")
    niche: str = Field(..., description="Industry or solution category")
    value_proposition: str = Field(..., description="Clear primary value proposition")
    cta_action: str = Field(default="Get Started Free", description="Call-to-Action button text")
    theme: str = Field(default="dark_glassmorphic", description="Design theme")


class WebGenerateLandingPageOutput(BlockOutput):
    html: str = Field(default="")
    theme: str = Field(default="")
    business_name: str = Field(default="")
    niche: str = Field(default="")


@register_block
class WebGenerateLandingPageBlock(Block):
    id: ClassVar[str] = "web_generate_landing_page"
    name: ClassVar[str] = "Generate Landing Page"
    description: ClassVar[str] = (
        "Synthesizes a production-grade, single-file responsive landing page with sticky navbar, "
        "hero badge & gradient title, bento grid features, interactive pricing, and footer."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = WebGenerateLandingPageInput
    output_schema: ClassVar[Type[BlockOutput]] = WebGenerateLandingPageOutput

    async def run(self, input_data: WebGenerateLandingPageInput) -> WebGenerateLandingPageOutput:
        res = generate_landing_page(
            business_name=input_data.business_name,
            niche=input_data.niche,
            value_proposition=input_data.value_proposition,
            cta_action=input_data.cta_action,
            theme=input_data.theme,
        )
        return WebGenerateLandingPageOutput(**res)

    def test_input(self) -> WebGenerateLandingPageInput:
        return WebGenerateLandingPageInput(
            business_name="Apex AI",
            niche="Autonomous Agency Systems",
            value_proposition="We build autonomous software delivery engines that scale B2B revenue.",
        )


# ==============================================================================
# 3. DESIGN AUDIT BLOCK
# ==============================================================================

class WebAuditDesignInput(BlockInput):
    html: str = Field(..., description="HTML markup to inspect")
    css: str = Field(default="", description="CSS styles to inspect")


class WebAuditDesignOutput(BlockOutput):
    score: int = Field(default=0)
    grade: str = Field(default="C")
    passed: bool = Field(default=False)
    factors: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


@register_block
class WebAuditDesignBlock(Block):
    id: ClassVar[str] = "web_audit_design"
    name: ClassVar[str] = "Audit Web Design"
    description: ClassVar[str] = (
        "Evaluates web page HTML/CSS against the 10-factor 100-point UX/UI Rubric: "
        "Heading structure, typography, glassmorphism, color harmony, responsiveness, "
        "micro-interactions, CTA architecture, semantic HTML, contrast, and clean performance."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = WebAuditDesignInput
    output_schema: ClassVar[Type[BlockOutput]] = WebAuditDesignOutput

    async def run(self, input_data: WebAuditDesignInput) -> WebAuditDesignOutput:
        res = audit_web_design(html_content=input_data.html, css_content=input_data.css)
        return WebAuditDesignOutput(**res)

    def test_input(self) -> WebAuditDesignInput:
        return WebAuditDesignInput(
            html="<header><h1>App</h1></header><main><section><h2>Feature</h2><button class='btn'>Go</button></section></main>",
            css="h1 { color: #fff; }",
        )


# ==============================================================================
# 4. COMPONENT GENERATION BLOCK
# ==============================================================================

class WebGenerateComponentInput(BlockInput):
    component_type: str = Field(..., description="Component type: 'hero', 'bento', or 'pricing'")
    title: str = Field(..., description="Component headline or module title")
    theme: str = Field(default="dark_glassmorphic", description="Design theme")


class WebGenerateComponentOutput(BlockOutput):
    component_type: str = Field(default="")
    title: str = Field(default="")
    html: str = Field(default="")
    css: str = Field(default="")


@register_block
class WebGenerateComponentBlock(Block):
    id: ClassVar[str] = "web_generate_component"
    name: ClassVar[str] = "Generate UI Component"
    description: ClassVar[str] = (
        "Generates modular, reusable UI components (Hero block, Bento grid, Pricing table) "
        "styled with the chosen design system."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = WebGenerateComponentInput
    output_schema: ClassVar[Type[BlockOutput]] = WebGenerateComponentOutput

    async def run(self, input_data: WebGenerateComponentInput) -> WebGenerateComponentOutput:
        res = generate_ui_component(
            component_type=input_data.component_type,
            title=input_data.title,
            theme=input_data.theme,
        )
        return WebGenerateComponentOutput(**res)

    def test_input(self) -> WebGenerateComponentInput:
        return WebGenerateComponentInput(
            component_type="bento",
            title="Next-Gen Architecture",
        )


# ==============================================================================
# 5. EMIL KOWALSKI MOTION & ANIMATION BLOCK
# ==============================================================================

class WebEmilMotionInput(BlockInput):
    css: str = Field(..., description="CSS content to audit and enhance")
    auto_inject: bool = Field(default=True, description="Automatically inject Emil Kowalski motion tokens")


class WebEmilMotionOutput(BlockOutput):
    score: int = Field(default=0)
    passed: bool = Field(default=False)
    issues: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    enhanced_css: str = Field(default="")
    tokens: dict[str, str] = Field(default_factory=dict)


@register_block
class WebEmilMotionBlock(Block):
    id: ClassVar[str] = "web_emil_motion"
    name: ClassVar[str] = "Emil Kowalski Motion Craft"
    description: ClassVar[str] = (
        "Audits CSS transitions against Emil Kowalski's motion craft guidelines: "
        "forbids 'transition: all', enforces 60fps composite properties (transform, opacity), "
        "applies spring/snappy curves, and ensures @media (prefers-reduced-motion) compliance."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = WebEmilMotionInput
    output_schema: ClassVar[Type[BlockOutput]] = WebEmilMotionOutput

    async def run(self, input_data: WebEmilMotionInput) -> WebEmilMotionOutput:
        lint_res = lint_animations(input_data.css)
        enhanced = inject_emil_motion_system(input_data.css) if input_data.auto_inject else input_data.css
        return WebEmilMotionOutput(
            score=lint_res["score"],
            passed=lint_res["passed"],
            issues=lint_res["issues"],
            recommendations=lint_res["recommendations"],
            enhanced_css=enhanced,
            tokens=lint_res["tokens"],
        )

    def test_input(self) -> WebEmilMotionInput:
        return WebEmilMotionInput(css=".btn { transition: all 0.3s ease; }")


# ==============================================================================
# 6. PAUL BAKAUS IMPECCABLE DESIGN LANGUAGE BLOCK
# ==============================================================================

class WebImpeccableInput(BlockInput):
    html: str = Field(..., description="HTML content to audit")
    css: str = Field(default="", description="CSS content to audit")


class WebImpeccableOutput(BlockOutput):
    score: int = Field(default=0)
    grade: str = Field(default="")
    passed: bool = Field(default=False)
    violations: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    tokens: dict[str, str] = Field(default_factory=dict)


@register_block
class WebImpeccableBlock(Block):
    id: ClassVar[str] = "web_impeccable_audit"
    name: ClassVar[str] = "Paul Bakaus Impeccable Audit"
    description: ClassVar[str] = (
        "Audits interfaces against Paul Bakaus's Impeccable Design Language: "
        "intentional whitespace, optical heading letter-spacing, generous card breathing room, "
        "and true composite surface contrast."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = WebImpeccableInput
    output_schema: ClassVar[Type[BlockOutput]] = WebImpeccableOutput

    async def run(self, input_data: WebImpeccableInput) -> WebImpeccableOutput:
        res = audit_impeccable(html_content=input_data.html, css_content=input_data.css)
        return WebImpeccableOutput(**res)

    def test_input(self) -> WebImpeccableInput:
        return WebImpeccableInput(
            html="<h1>Hero</h1><div class='card' style='padding: 32px;'>Ample whitespace</div>",
            css="h1 { letter-spacing: -0.025em; }",
        )


# ==============================================================================
# 7. LEON TASTE-SKILL ANTI-SLOP & ART DIRECTION BLOCK
# ==============================================================================

class WebTasteRefineInput(BlockInput):
    html: str = Field(..., description="HTML markup to review")
    niche_or_prompt: str = Field(default="", description="Business niche or prompt to infer art direction")


class WebTasteRefineOutput(BlockOutput):
    score: int = Field(default=0)
    verdict: str = Field(default="")
    slop_phrases_found: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    art_direction: dict[str, Any] = Field(default_factory=dict)
    cleaned_copy_sample: str = Field(default="")


@register_block
class WebTasteRefineBlock(Block):
    id: ClassVar[str] = "web_taste_refine"
    name: ClassVar[str] = "Leon Taste-Skill Anti-Slop"
    description: ClassVar[str] = (
        "Applies Leon's Taste-Skill framework: detects and cleans AI marketing slop, "
        "infers tailored art direction (B2B, developer terminal, or minimal editorial), "
        "and enforces asymmetric layout density."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = WebTasteRefineInput
    output_schema: ClassVar[Type[BlockOutput]] = WebTasteRefineOutput

    async def run(self, input_data: WebTasteRefineInput) -> WebTasteRefineOutput:
        audit_res = audit_taste(html_content=input_data.html)
        art_dir = infer_art_direction(input_data.niche_or_prompt)
        cleaned_text = clean_taste_slop(input_data.html)
        return WebTasteRefineOutput(
            score=audit_res["score"],
            verdict=audit_res["verdict"],
            slop_phrases_found=audit_res["slop_phrases_found"],
            recommendations=audit_res["recommendations"],
            art_direction=art_dir,
            cleaned_copy_sample=cleaned_text[:200],
        )

    def test_input(self) -> WebTasteRefineInput:
        return WebTasteRefineInput(
            html="<h1>Unlock the power of our game-changer platform</h1>",
            niche_or_prompt="developer infrastructure",
        )


# ==============================================================================
# 8. FIGMA MCP DESIGN INSPECTOR BLOCK
# ==============================================================================

class FigmaInspectDesignInput(BlockInput):
    file_key: str = Field(..., description="Figma file key")
    node_id: Optional[str] = Field(default=None, description="Optional component node ID to inspect")


class FigmaInspectDesignOutput(BlockOutput):
    success: bool = Field(default=False)
    file_name: str = Field(default="")
    tokens: dict[str, str] = Field(default_factory=dict)
    css_variables: str = Field(default="")
    node_data: Optional[dict[str, Any]] = Field(default=None)
    is_mock: bool = Field(default=False)
    error: Optional[str] = Field(default=None)


@register_block
class FigmaInspectDesignBlock(Block):
    id: ClassVar[str] = "figma_inspect_design"
    name: ClassVar[str] = "Inspect Figma Design (MCP)"
    description: ClassVar[str] = (
        "Inspects Figma files and component nodes via Figma MCP / REST API, extracting "
        "color fills, typography, layout properties, and converting them to CSS variable tokens."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = FigmaInspectDesignInput
    output_schema: ClassVar[Type[BlockOutput]] = FigmaInspectDesignOutput

    async def run(self, input_data: FigmaInspectDesignInput) -> FigmaInspectDesignOutput:
        provider = get_figma_provider()
        is_mock = getattr(provider, "__class__", None).__name__ == "MockFigmaProvider"
        tokens_res = await provider.extract_design_tokens(input_data.file_key)

        node_data = None
        if input_data.node_id:
            node_res = await provider.get_node(input_data.file_key, input_data.node_id)
            node_data = node_res if node_res.get("success") else None

        err = None
        if not tokens_res.get("success", False):
            err = str(tokens_res.get("error", "Failed to retrieve Figma design tokens"))

        return FigmaInspectDesignOutput(
            success=tokens_res.get("success", False),
            file_name=str(tokens_res.get("file_name", "Figma Design")),
            tokens=tokens_res.get("tokens", {}),
            css_variables=tokens_res.get("css_variables", ""),
            node_data=node_data,
            is_mock=is_mock,
            error=err,
        )

    def test_input(self) -> FigmaInspectDesignInput:
        return FigmaInspectDesignInput(file_key="figma_sample_key_123")


# ==============================================================================
# 9. PLAYWRIGHT REAL-BROWSER TEST BLOCK
# ==============================================================================

class WebPlaywrightTestInput(BlockInput):
    html: Optional[str] = Field(default=None, description="HTML markup to test in real headless Chrome")
    html_file_path: Optional[str] = Field(default=None, description="Path to saved HTML deliverable file")
    capture_screenshot: bool = Field(default=True, description="Capture full-page screenshot")


class WebPlaywrightTestOutput(BlockOutput):
    success: bool = Field(default=False)
    passed: bool = Field(default=False)
    title: str = Field(default="")
    duration_ms: float = Field(default=0.0)
    viewports: dict[str, Any] = Field(default_factory=dict)
    interactive_elements: dict[str, Any] = Field(default_factory=dict)
    console_errors: list[str] = Field(default_factory=list)
    has_overflow_bug: bool = Field(default=False)
    screenshot_path: Optional[str] = Field(default=None)


@register_block
class WebPlaywrightTestBlock(Block):
    id: ClassVar[str] = "web_playwright_test"
    name: ClassVar[str] = "Playwright Real-Browser Test"
    description: ClassVar[str] = (
        "Executes live headless Chrome tests via Playwright: verifies DOM initialization, "
        "zero console errors, multi-viewport layout (Mobile, Tablet, Desktop), catches "
        "horizontal overflow bugs, tests interactive clicks, and captures full-page screenshot."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = WebPlaywrightTestInput
    output_schema: ClassVar[Type[BlockOutput]] = WebPlaywrightTestOutput

    async def run(self, input_data: WebPlaywrightTestInput) -> WebPlaywrightTestOutput:
        res = await run_playwright_test(
            html_content=input_data.html,
            html_file_path=input_data.html_file_path,
            capture_screenshot=input_data.capture_screenshot,
        )
        return WebPlaywrightTestOutput(
            success=res.get("success", False),
            passed=res.get("passed", False),
            title=str(res.get("title", "")),
            duration_ms=float(res.get("duration_ms", 0.0)),
            viewports=res.get("viewports", {}),
            interactive_elements=res.get("interactive_elements", {}),
            console_errors=res.get("console_errors", []),
            has_overflow_bug=bool(res.get("has_overflow_bug", False)),
            screenshot_path=res.get("screenshot_path"),
        )

    def test_input(self) -> WebPlaywrightTestInput:
        return WebPlaywrightTestInput(
            html="<!DOCTYPE html><html><head><title>Test</title></head><body><h1>Hello</h1></body></html>",
        )

