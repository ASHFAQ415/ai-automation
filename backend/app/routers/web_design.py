"""Web Design & UI/UX Architecture API Router."""
from __future__ import annotations

import logging
from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.web_design.engine import (
    audit_web_design,
    generate_design_system,
    generate_landing_page,
    generate_ui_component,
    list_available_themes,
)

logger = logging.getLogger("web_design_router")
router = APIRouter(prefix="/api/web-design", tags=["Web Design"])


class GenerateLandingPageRequest(BaseModel):
    business_name: str = Field(..., description="Business or platform name")
    niche: str = Field(..., description="Industry or solution category")
    value_proposition: str = Field(..., description="Primary value proposition")
    cta_action: str = Field(default="Get Started Free", description="Call to Action button text")
    theme: str = Field(default="dark_glassmorphic", description="Theme identifier")


class GenerateDesignSystemRequest(BaseModel):
    theme: str = Field(default="dark_glassmorphic", description="Theme name")


class AuditDesignRequest(BaseModel):
    html: str = Field(..., description="HTML markup to evaluate")
    css: str = Field(default="", description="CSS styles to evaluate")


class GenerateComponentRequest(BaseModel):
    component_type: str = Field(..., description="'hero', 'bento', or 'pricing'")
    title: str = Field(..., description="Headline or component label")
    theme: str = Field(default="dark_glassmorphic", description="Theme identifier")


@router.get("/themes")
async def get_themes():
    """List all available high-fidelity web design themes."""
    return {"themes": list_available_themes()}


@router.post("/generate")
async def generate_landing_page_endpoint(req: GenerateLandingPageRequest):
    """Generate a production-grade, single-file responsive glassmorphic landing page."""
    page_data = generate_landing_page(
        business_name=req.business_name,
        niche=req.niche,
        value_proposition=req.value_proposition,
        cta_action=req.cta_action,
        theme=req.theme,
    )
    # Also run 10-factor audit
    audit = audit_web_design(page_data["html"])
    return {
        **page_data,
        "audit": audit,
    }


@router.post("/design-system")
async def generate_design_system_endpoint(req: GenerateDesignSystemRequest):
    """Generate complete CSS variable tokens and base utility classes."""
    return generate_design_system(theme_name=req.theme)


@router.post("/audit")
async def audit_design_endpoint(req: AuditDesignRequest):
    """Audit HTML/CSS out of 100 points against the 10-factor UX/UI rubric."""
    return audit_web_design(html_content=req.html, css_content=req.css)


@router.post("/component")
async def generate_component_endpoint(req: GenerateComponentRequest):
    """Generate modular modern UI component code."""
    return generate_ui_component(
        component_type=req.component_type,
        title=req.title,
        theme=req.theme,
    )


# ------------------------------------------------------------------------------
# Emil Kowalski, Paul Bakaus, Leon Taste, Figma & Playwright Endpoints
# ------------------------------------------------------------------------------

class EmilMotionRequest(BaseModel):
    css: str = Field(..., description="CSS code to audit and enhance")
    auto_inject: bool = Field(default=True, description="Inject Emil Kowalski motion tokens")


class ImpeccableAuditRequest(BaseModel):
    html: str = Field(..., description="HTML content to audit")
    css: str = Field(default="", description="CSS content to audit")


class TasteRefineRequest(BaseModel):
    html: str = Field(..., description="HTML markup to review")
    niche_or_prompt: str = Field(default="", description="Business niche to infer art direction")


class FigmaTokensRequest(BaseModel):
    file_key: str = Field(..., description="Figma file key")


class PlaywrightTestRequest(BaseModel):
    html: Optional[str] = Field(default=None, description="HTML markup to test in real headless Chrome")
    html_file_path: Optional[str] = Field(default=None, description="Path to saved HTML deliverable file")
    capture_screenshot: bool = Field(default=True, description="Capture full-page screenshot")


@router.post("/emil-motion")
async def emil_motion_endpoint(req: EmilMotionRequest):
    """Audit CSS transitions against Emil Kowalski's 60fps composite motion rules."""
    from app.services.web_design.skills.emil_motion import inject_emil_motion_system, lint_animations
    lint_res = lint_animations(req.css)
    enhanced = inject_emil_motion_system(req.css) if req.auto_inject else req.css
    return {**lint_res, "enhanced_css": enhanced}


@router.post("/impeccable-audit")
async def impeccable_audit_endpoint(req: ImpeccableAuditRequest):
    """Audit interface markup against Paul Bakaus's Impeccable Design Language."""
    from app.services.web_design.skills.impeccable import audit_impeccable
    return audit_impeccable(html_content=req.html, css_content=req.css)


@router.post("/taste-refine")
async def taste_refine_endpoint(req: TasteRefineRequest):
    """Apply Leon's Taste-Skill: audit AI slop and infer tailored art direction."""
    from app.services.web_design.skills.taste import audit_taste, clean_taste_slop, infer_art_direction
    audit_res = audit_taste(html_content=req.html)
    art_dir = infer_art_direction(req.niche_or_prompt)
    cleaned = clean_taste_slop(req.html)
    return {
        "audit": audit_res,
        "art_direction": art_dir,
        "cleaned_sample": cleaned[:300],
    }


@router.post("/figma-tokens")
async def figma_tokens_endpoint(req: FigmaTokensRequest):
    """Extract design tokens and CSS variables from Figma via MCP provider."""
    from app.services.figma_provider import get_figma_provider
    provider = get_figma_provider()
    return await provider.extract_design_tokens(req.file_key)


@router.post("/playwright-test")
async def playwright_test_endpoint(req: PlaywrightTestRequest):
    """Execute live headless Chrome test via Playwright to verify DOM and viewports."""
    from app.services.web_design.playwright_tester import run_playwright_test
    return await run_playwright_test(
        html_content=req.html,
        html_file_path=req.html_file_path,
        capture_screenshot=req.capture_screenshot,
    )

