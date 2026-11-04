"""Master Growth Service coordinating SEO, AEO, Analytics, Audit, and Syndication."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.config import settings
from app.services.growth.analytics_engine import inject_ga4_tracking
from app.services.growth.audit_engine import audit_project_html
from app.services.growth.seo_engine import (
    check_indexing_directives,
    generate_json_ld_schema,
    generate_robots_txt,
    generate_sitemap,
    inject_gsc_verification,
)
from app.services.growth.syndication_engine import (
    generate_local_directory_submissions,
    generate_reddit_aeo_campaign,
)

logger = logging.getLogger("growth.service")


class GrowthService:
    """Orchestrates comprehensive growth, search engine, audit, and distribution flows."""

    def resolve_project_path(self, target: str) -> Path:
        """Resolve project path relative to workspace or absolute."""
        p = Path(target)
        if not p.is_absolute():
            # Check relative to current working directory or backend/projects
            workspace_root = Path(__file__).resolve().parent.parent.parent.parent
            candidate1 = workspace_root / target
            candidate2 = workspace_root / "projects" / target
            if candidate1.exists():
                return candidate1
            if candidate2.exists():
                return candidate2
        return p

    def run_seo_suite(
        self,
        project_path: Path,
        base_url: str = "https://example.com",
        gsc_token: str = "",
    ) -> dict[str, Any]:
        """Generate sitemap.xml, robots.txt, schema.json, inject GSC token, and check indexing."""
        token = gsc_token or getattr(settings, "GOOGLE_SITE_VERIFICATION", "")
        sitemap_path = generate_sitemap(project_path, base_url)
        robots_path = generate_robots_txt(project_path, base_url, allow_ai_bots=True)
        gsc_injected = False
        if token:
            gsc_injected = inject_gsc_verification(project_path, token)

        # Build schema metadata
        project_name = project_path.name.replace("_", " ").title()
        schema_path = generate_json_ld_schema(project_path, {
            "title": project_name,
            "description": f"Production-verified autonomous application: {project_name}.",
            "base_url": base_url,
        })
        indexing = check_indexing_directives(project_path)

        return {
            "sitemap_xml": str(sitemap_path),
            "robots_txt": str(robots_path),
            "schema_json": str(schema_path),
            "gsc_verification_injected": gsc_injected,
            "indexing_readiness": indexing,
        }

    def run_analytics_suite(self, project_path: Path, ga4_id: str = "") -> dict[str, Any]:
        """Inject GA4 script and wire automated conversion events."""
        mid = ga4_id or getattr(settings, "GA4_MEASUREMENT_ID", "")
        if not mid:
            mid = "G-HE99EXAMPLE"  # Sensible placeholder if none provided
        injected = inject_ga4_tracking(project_path, mid)
        return {
            "ga4_measurement_id": mid,
            "injected": injected,
        }

    def run_audit_suite(self, project_path: Path) -> dict[str, Any]:
        """Execute Lighthouse & DOM validation on mobile viewport, broken links, forms, and buttons."""
        return audit_project_html(project_path)

    def run_syndication_suite(self, project_path: Path, base_url: str = "https://example.com") -> dict[str, Any]:
        """Generate local directory submission payloads and Reddit/AEO campaigns."""
        project_name = project_path.name.replace("_", " ").title()
        dir_packet = generate_local_directory_submissions(project_path, {
            "name": project_name,
            "website": base_url,
            "description": f"Autonomous software deliverable: {project_name}. High performance, verified quality.",
        })
        reddit_packet = generate_reddit_aeo_campaign(project_path, {
            "name": project_name,
            "problem": "Manual repetitive coding and fragile unverified web deliverables",
            "solution": "Autonomous lead-to-cash architecture with deterministic static verification and headless Playwright QA",
            "tech_stack": "FastAPI, Python 3.10+, Playwright, Modern CSS",
        })
        return {
            "directory_packet_md": str(dir_packet),
            "reddit_aeo_campaign_md": str(reddit_packet),
        }

    def run_full_growth_suite(
        self,
        target_path: str,
        base_url: str = "https://example.com",
        ga4_id: str = "",
        gsc_token: str = "",
    ) -> dict[str, Any]:
        """Execute the end-to-end Growth, SEO, AEO, Analytics & Quality Audit suite."""
        project_path = self.resolve_project_path(target_path)
        if not project_path.exists():
            raise FileNotFoundError(f"Target project path does not exist: {project_path}")

        logger.info("Executing Full Growth Suite on %s", project_path)

        seo_results = self.run_seo_suite(project_path, base_url=base_url, gsc_token=gsc_token)
        analytics_results = self.run_analytics_suite(project_path, ga4_id=ga4_id)
        audit_results = self.run_audit_suite(project_path)
        syndication_results = self.run_syndication_suite(project_path, base_url=base_url)

        return {
            "project_name": project_path.name,
            "project_path": str(project_path),
            "seo": seo_results,
            "analytics": analytics_results,
            "audit": audit_results,
            "syndication": syndication_results,
            "status": "COMPLETED",
        }


growth_service = GrowthService()

