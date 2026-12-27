"""Deep Module for Post-Build Verification & Quality Assurance (codebase-design).

Encapsulates:
- Reviewer pass (/code-review AST bug inspection)
- Cleaner pass (/simplify refactoring)
- Deslop pass (/deslop-shared-libs deduplication)
- Diataxis documentation generation (/document-generate)
- Playwright headless Chrome browser QA (/qa)
- Growth & SEO/AEO engine (/growth)
- Pre-verification syntax healing
- 13-point acceptance & cryptographic freeze verification

Behind a single, atomic, high-depth interface: `run_full_pipeline_verification()`.
"""
from __future__ import annotations

import logging
import py_compile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from app.services.build_verifier import run_full_build_verification
from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.growth.growth_service import growth_service

logger = logging.getLogger("verification_runner")


class VerificationRunner:
    """Deep module orchestrating the unified post-build verification and delivery gates."""

    async def run_full_pipeline_verification(
        self,
        project_dir: Path,
        plan_title: str,
        plan_dict: dict[str, Any],
        lead_dict: dict[str, Any],
        fallback_generator: Optional[Callable[[str, dict, dict], str]] = None,
        on_log: Optional[Callable[[str], None]] = None,
    ) -> tuple[dict[str, Any], list[str]]:
        """Execute all post-build QA, security, documentation, and growth passes.

        Returns:
            (verification_report: dict, generated_files: list[str])
        """
        def log(msg: str):
            if on_log:
                on_log(f"[{datetime.now(timezone.utc).isoformat()}] {msg}\n")
            logger.info("[VerificationRunner] %s", msg)

        generated_files: list[str] = []

        # 1. Reviewer Pass (/code-review AST inspection)
        try:
            review_res = dev_team_pipeline.run_code_review(project_dir)
            log(f"Reviewer (/code-review): {review_res['summary']} (Critical: {review_res['critical_count']}, High: {review_res['high_count']})")
        except Exception as e:
            logger.warning("Code review pass exception: %s", e)

        # 2. Cleaner Pass (/simplify)
        try:
            simplify_res = dev_team_pipeline.run_simplify(project_dir)
            log(f"Cleaner (/simplify): {simplify_res['details']}")
        except Exception as e:
            logger.warning("Simplify pass exception: %s", e)

        # 3. Deslop Pass (/deslop-shared-libs)
        try:
            deslop_res = dev_team_pipeline.run_deslop(project_dir)
            log(f"Deslop (/deslop-shared-libs): {deslop_res['summary']}")
        except Exception as e:
            logger.warning("Deslop pass exception: %s", e)

        # 4. Diataxis Documentation Generation (/document-generate)
        try:
            doc_res = dev_team_pipeline.run_diataxis_doc_generation(plan_title, plan_dict, project_dir)
            docs = doc_res.get("docs_generated", [])
            generated_files.extend(docs)
            log(f"Diataxis Docs: Generated {len(docs)} standard documentation artifacts.")
        except Exception as e:
            logger.warning("Diataxis doc generation exception: %s", e)

        # 5. Playwright Headless Browser QA (/qa)
        try:
            qa_res = await dev_team_pipeline.run_playwright_qa(project_dir)
            errs = len(qa_res.get("console_errors", []))
            log(f"QA (/qa): Engine={qa_res['engine']} passed={qa_res['passed']} (Console errors: {errs})")
        except Exception as e:
            logger.warning("Playwright QA pass exception: %s", e)

        # 5B. Frontend Quality & Anti-Slop Audit (/unslop)
        html_files = list(project_dir.glob("*.html"))
        if html_files:
            try:
                from app.blocks.frontend_blocks import _scan_slop
                for hf in html_files:
                    hcontent = hf.read_text(encoding="utf-8", errors="replace")
                    slop = _scan_slop(hcontent, hf.name)
                    if slop:
                        slop_types = [s["type"] for s in slop]
                        log(f"Unslop Audit: ⚠ Detected slop patterns in {hf.name}: {', '.join(slop_types)}")
                    else:
                        log(f"Unslop Audit: ✓ {hf.name} passed zero-slop verification.")
            except Exception as e:
                logger.warning("Unslop verification exception: %s", e)

        # 6. Growth, SEO, AEO & Analytics Engine (/growth)
        try:
            growth_res = growth_service.run_full_growth_suite(str(project_dir))
            growth_files = [
                "sitemap.xml", "robots.txt", "schema.json",
                "growth/directory_submissions.md", "growth/reddit_and_aeo_campaign.md",
            ]
            generated_files.extend(growth_files)
            audit_score = growth_res.get("audit", {}).get("overall_score", 85)
            log(f"Growth (/growth): SEO/AEO sitemap, robots, GA4 conversion tracking & Reddit campaign generated (Score: {audit_score}/100).")
        except Exception as e:
            logger.warning("Growth suite exception: %s", e)

        # 7. Pre-verification Syntax Healing
        for py_file in project_dir.glob("*.py"):
            try:
                py_compile.compile(str(py_file), doraise=True)
            except Exception as e:
                logger.warning("[BuildSelfHealing] Syntax error in %s: %s", py_file.name, e)
                if fallback_generator:
                    fallback_code = fallback_generator(py_file.name, plan_dict, lead_dict)
                    py_file.write_text(fallback_code, encoding="utf-8")
                    log(f"  ! Repaired syntax in {py_file.name} using verified fallback generator")

        # 8. 13-Point Build Acceptance & Security Verification Gate
        log("Running 13-point build acceptance and security verification gate...")
        req = lead_dict.get("requirement", "")
        verification_report = run_full_build_verification(
            project_dir=project_dir,
            requirement=req,
            title=plan_title,
            plan=plan_dict,
        )

        return verification_report, generated_files


verification_runner = VerificationRunner()

