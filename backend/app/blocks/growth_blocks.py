"""Growth, SEO, AEO, Quality Audit & Skills Discovery Tool Blocks for Hermes Swarm."""
from __future__ import annotations

import asyncio
import logging
import shutil
from pathlib import Path
from typing import Any, ClassVar, Type

from pydantic import Field

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)
from app.services.growth.growth_service import growth_service

logger = logging.getLogger("blocks.growth")

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent.parent


def _safe_resolve_project(target: str) -> Path:
    p = Path(target)
    if not p.is_absolute():
        c1 = WORKSPACE_ROOT / target
        c2 = WORKSPACE_ROOT / "projects" / target
        if c1.exists():
            return c1
        if c2.exists():
            return c2
    return p


# ==============================================================================
# 1. GROWTH & SEO AUDIT BLOCK
# ==============================================================================

class GrowthAuditInput(BlockInput):
    target_path: str = Field(..., description="Project folder path to audit (e.g. 'projects/gods_eye_view')")
    base_url: str = Field(default="https://example.com", description="Live production URL for sitemap & schema generation")
    ga4_id: str = Field(default="", description="Optional Google Analytics 4 Measurement ID (e.g. 'G-XXXXXXXXXX')")
    gsc_token: str = Field(default="", description="Optional Google Search Console site verification token")


class GrowthAuditOutput(BlockOutput):
    project_name: str
    overall_quality_score: int
    audit_status: str
    seo_summary: dict[str, Any]
    analytics_summary: dict[str, Any]
    syndication_summary: dict[str, Any]


@register_block
class GrowthAuditBlock(Block):
    id: ClassVar[str] = "growth_audit"
    name: ClassVar[str] = "Growth & Quality Auditor"
    description: ClassVar[str] = (
        "Runs full SEO, AEO, sitemap generation, robots.txt, GA4 tracking injection, "
        "mobile responsiveness audit, broken link & button validation, and Reddit/directory marketing campaign."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = GrowthAuditInput
    output_schema: ClassVar[Type[BlockOutput]] = GrowthAuditOutput

    async def run(self, inputs: GrowthAuditInput) -> GrowthAuditOutput:
        results = growth_service.run_full_growth_suite(
            target_path=inputs.target_path,
            base_url=inputs.base_url,
            ga4_id=inputs.ga4_id,
            gsc_token=inputs.gsc_token,
        )
        audit = results.get("audit", {})
        return GrowthAuditOutput(
            project_name=results["project_name"],
            overall_quality_score=audit.get("overall_score", 85),
            audit_status=audit.get("status", "PASS"),
            seo_summary=results.get("seo", {}),
            analytics_summary=results.get("analytics", {}),
            syndication_summary=results.get("syndication", {}),
        )


# ==============================================================================
# 2. SITEMAP & ROBOTS GENERATOR BLOCK
# ==============================================================================

class GenerateSitemapInput(BlockInput):
    target_path: str = Field(..., description="Project folder path to generate sitemap.xml and robots.txt for")
    base_url: str = Field(default="https://example.com", description="Base public URL")


class GenerateSitemapOutput(BlockOutput):
    sitemap_path: str
    robots_path: str
    indexing_readiness: dict[str, Any]


@register_block
class GenerateSitemapBlock(Block):
    id: ClassVar[str] = "generate_sitemap"
    name: ClassVar[str] = "Sitemap & Robots Generator"
    description: ClassVar[str] = "Generates compliant sitemap.xml and robots.txt with AEO crawler rules (GPTBot, PerplexityBot, ClaudeBot)."
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = GenerateSitemapInput
    output_schema: ClassVar[Type[BlockOutput]] = GenerateSitemapOutput

    async def run(self, inputs: GenerateSitemapInput) -> GenerateSitemapOutput:
        proj_path = _safe_resolve_project(inputs.target_path)
        res = growth_service.run_seo_suite(proj_path, base_url=inputs.base_url)
        return GenerateSitemapOutput(
            sitemap_path=res["sitemap_xml"],
            robots_path=res["robots_txt"],
            indexing_readiness=res["indexing_readiness"],
        )


# ==============================================================================
# 3. ANALYTICS & CONVERSION TRACKING BLOCK
# ==============================================================================

class SetupAnalyticsInput(BlockInput):
    target_path: str = Field(..., description="Project folder path")
    ga4_id: str = Field(..., description="Google Analytics 4 Measurement ID (e.g. 'G-XXXXXXXXXX')")


class SetupAnalyticsOutput(BlockOutput):
    injected: bool
    ga4_id: str


@register_block
class SetupAnalyticsBlock(Block):
    id: ClassVar[str] = "setup_analytics"
    name: ClassVar[str] = "Google Analytics Setup"
    description: ClassVar[str] = "Injects GA4 gtag.js with automated form submission and CTA button click conversion tracking."
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = SetupAnalyticsInput
    output_schema: ClassVar[Type[BlockOutput]] = SetupAnalyticsOutput

    async def run(self, inputs: SetupAnalyticsInput) -> SetupAnalyticsOutput:
        proj_path = _safe_resolve_project(inputs.target_path)
        res = growth_service.run_analytics_suite(proj_path, ga4_id=inputs.ga4_id)
        return SetupAnalyticsOutput(
            injected=res["injected"],
            ga4_id=res["ga4_measurement_id"],
        )


# ==============================================================================
# 4. REDDIT TALK & AEO CITATION BLOCK
# ==============================================================================

class GenerateAeoRedditInput(BlockInput):
    target_path: str = Field(..., description="Project folder path")
    base_url: str = Field(default="https://example.com", description="Website URL")


class GenerateAeoRedditOutput(BlockOutput):
    directory_guide_path: str
    reddit_aeo_campaign_path: str


@register_block
class GenerateAeoRedditBlock(Block):
    id: ClassVar[str] = "generate_aeo_reddit"
    name: ClassVar[str] = "Reddit Marketing & AEO Generator"
    description: ClassVar[str] = "Generates high-value anti-ban Reddit discussion posts, local directory submission packets, and AEO cite blocks."
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = GenerateAeoRedditInput
    output_schema: ClassVar[Type[BlockOutput]] = GenerateAeoRedditOutput

    async def run(self, inputs: GenerateAeoRedditInput) -> GenerateAeoRedditOutput:
        proj_path = _safe_resolve_project(inputs.target_path)
        res = growth_service.run_syndication_suite(proj_path, base_url=inputs.base_url)
        return GenerateAeoRedditOutput(
            directory_guide_path=res["directory_packet_md"],
            reddit_aeo_campaign_path=res["reddit_aeo_campaign_md"],
        )


# ==============================================================================
# 5. SKILLS SEARCH & DISCOVERY BLOCK (find-skills)
# ==============================================================================

class SkillsSearchInput(BlockInput):
    query: str = Field(..., description="Keyword or capability to search on skills.sh (e.g. 'react performance', 'seo')")
    owner: str = Field(default="", description="Optional GitHub owner to scope search (e.g. 'vercel-labs', 'mattpocock')")


class SkillsSearchOutput(BlockOutput):
    query: str
    results_count: int
    discovered_skills: list[dict[str, str]]
    cli_command_hint: str


@register_block
class SkillsSearchBlock(Block):
    id: ClassVar[str] = "search_skills"
    name: ClassVar[str] = "Agent Skills Explorer"
    description: ClassVar[str] = "Searches the open agent skills ecosystem (skills.sh / npx skills) for capabilities."
    category: ClassVar[BlockCategory] = BlockCategory.SKILL
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = SkillsSearchInput
    output_schema: ClassVar[Type[BlockOutput]] = SkillsSearchOutput

    async def run(self, inputs: SkillsSearchInput) -> SkillsSearchOutput:
        npx_bin = shutil.which("npx") or "npx.cmd"
        cmd = [npx_bin, "skills", "find", inputs.query]
        if inputs.owner:
            cmd.extend(["--owner", inputs.owner])

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=25.0)
            raw = stdout.decode("utf-8", errors="replace")
        except Exception:
            raw = ""

        # Parse skill suggestions from raw output
        lines = [line.strip() for line in raw.splitlines() if line.strip()]
        discovered = []
        for line in lines[:10]:
            if line.startswith(("-", "•", "✓", "|")) or "/" in line:
                discovered.append({"entry": line})

        return SkillsSearchOutput(
            query=inputs.query,
            results_count=len(discovered),
            discovered_skills=discovered,
            cli_command_hint="npx skills add <package> --skill <name> -y",
        )
