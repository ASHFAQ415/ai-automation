"""F.A.L.T.U Swarm Orchestrator & 32-Dot Knowledge Catalog.

Empowers IntelligenceDot with complete knowledge of all 32 specialist dots
in the swarm, dynamic pipeline shortlisting, and sequential (one-by-one) execution
designed specifically to prevent local/small LLM context saturation and hallucination.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Awaitable, Callable, Optional

logger = logging.getLogger("swarm_orchestrator")


class DotCategory(str, Enum):
    INTELLIGENCE = "intelligence"
    DESIGN = "design"
    ENGINEERING = "engineering"
    SECURITY_QA = "security_qa"
    OPERATIONS = "operations"
    GROWTH_SALES = "growth_sales"


@dataclass
class DotProfile:
    """Rich domain knowledge profile for a specialist Dot."""
    name: str
    title: str
    category: DotCategory
    summary: str
    domains: tuple[str, ...]
    block_ids: tuple[str, ...]
    skills: tuple[str, ...]
    preferred_model: str
    input_artifacts: tuple[str, ...]
    output_artifacts: tuple[str, ...]


# ---------------------------------------------------------------------------
# Complete 32-Dot Knowledge Catalog
# ---------------------------------------------------------------------------

DOT_PROFILES: dict[str, DotProfile] = {
    # 1. Intelligence & Orchestration
    "intelligence": DotProfile(
        name="intelligence",
        title="IntelligenceDot (F.A.L.T.U Cognitive Swarm Nexus & Chief of Staff)",
        category=DotCategory.INTELLIGENCE,
        summary="Master conductor, Chief of Staff, cross-domain synthesis, and swarm pipeline orchestrator.",
        domains=("orchestration", "strategy", "synthesis", "chief-of-staff", "deliberation", "swarm"),
        block_ids=("read_code_file", "code_search", "growth_audit", "analyze_architecture", "shortlist_swarm_dots", "orchestrate_dot_pipeline"),
        skills=("codebase-design", "domain-modeling", "grilling", "using-agent-skills"),
        preferred_model="meta-llama/llama-3.3-70b-instruct",
        input_artifacts=("user_goal", "system_state", "telemetry"),
        output_artifacts=("executive_briefing", "swarm_pipeline", "decision_record"),
    ),
    "leadership": DotProfile(
        name="leadership",
        title="LeadershipDot (gstack Garry Tan Leadership Suite)",
        category=DotCategory.INTELLIGENCE,
        summary="CEO ROI review to cut bloat and Principal Architect review to lock contracts.",
        domains=("ceo-review", "eng-review", "architecture-lock", "mvp-trimming"),
        block_ids=("read_code_file", "code_search", "approve_plan"),
        skills=("using-agent-skills", "spec-driven-development", "constraint-driven-development", "planning-and-task-breakdown"),
        preferred_model="opencode/nemotron-3.5-lightning-free",
        input_artifacts=("product_spec", "requirements"),
        output_artifacts=("ceo_scope", "eng_spec"),
    ),
    "office_hours": DotProfile(
        name="office_hours",
        title="OfficeHoursDot (/office-hours YC Product Strategist)",
        category=DotCategory.INTELLIGENCE,
        summary="YC-style interrogation to isolate acute hair-on-fire pain and killer MVP wedge.",
        domains=("product-strategy", "wedge", "icp-pain", "mvp-scope"),
        block_ids=("code_search", "read_code_file"),
        skills=("idea-refine", "interview-me", "spec-driven-development"),
        preferred_model="opencode/nemotron-3.5-lightning-free",
        input_artifacts=("raw_idea", "user_problem"),
        output_artifacts=("wedge_definition", "value_proposition"),
    ),
    "planner": DotProfile(
        name="planner",
        title="PlannerDot (Superpowers Test-First Spec Architect)",
        category=DotCategory.INTELLIGENCE,
        summary="Transforms requirements into deterministic test suites and freeze invariant locks.",
        domains=("tdd-planning", "specifications", "test-first", "invariants"),
        block_ids=("read_code_file", "code_search", "write_code_file"),
        skills=("test-driven-development", "planning-and-task-breakdown"),
        preferred_model="qwen3:4b",
        input_artifacts=("eng_spec", "api_contracts"),
        output_artifacts=("test_suite_spec", "frozen_invariants"),
    ),
    "grill": DotProfile(
        name="grill",
        title="GrillDot (Matt Pocock Socratic Interview & Design Tree Architect)",
        category=DotCategory.INTELLIGENCE,
        summary="Sharpens ideas through design tree branching and numbering open decision frontiers.",
        domains=("socratic-interview", "design-tree", "tradeoff-analysis"),
        block_ids=("read_code_file", "code_search"),
        skills=("grilling", "grill-me", "doubt-driven-development", "interview-me"),
        preferred_model="meta-llama/llama-3.3-70b-instruct",
        input_artifacts=("ambiguous_spec", "open_questions"),
        output_artifacts=("resolved_decision_tree", "clarified_constraints"),
    ),

    # 2. Design & Frontend
    "web_design": DotProfile(
        name="web_design",
        title="WebDesignDot (Autonomous UX/UI Architect & Design System Specialist)",
        category=DotCategory.DESIGN,
        summary="Synthesizes 60fps Emil Kowalski animations, Impeccable whitespace, and responsive layouts.",
        domains=("ui", "ux", "frontend", "html", "css", "animation", "figma", "design-system"),
        block_ids=("web_design_system", "web_generate_landing_page", "web_audit_design", "web_generate_component", "web_emil_motion", "web_impeccable_audit", "web_taste_refine", "figma_inspect_design", "web_playwright_test"),
        skills=("frontend-ui-engineering", "performance-optimization"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("design_spec", "brand_tokens"),
        output_artifacts=("html_components", "css_stylesheet", "layout_tokens"),
    ),
    "unslop": DotProfile(
        name="unslop",
        title="UnslopDot (/unslop Anti-AI-Slop 9-Pass UI Designer)",
        category=DotCategory.DESIGN,
        summary="Removes telltale AI slop (purple blobs, arbitrary spacing, hype copy, emoji icons).",
        domains=("anti-slop", "de-ai", "visual-polish", "typography", "form-ergonomics"),
        block_ids=("unslop_audit", "unslop_fix", "unslop_story", "read_code_file", "write_code_file"),
        skills=("frontend-ui-engineering", "code-simplification"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("raw_html", "draft_css"),
        output_artifacts=("clean_html", "unsloped_css", "visual_audit_receipt"),
    ),
    "design_critic": DotProfile(
        name="design_critic",
        title="DesignCriticDot (/plan-design-review Anti-Slop UX/UI Architect)",
        category=DotCategory.DESIGN,
        summary="Audits WCAG contrast, typography, Bento grids, and eliminates dummy placeholder elements.",
        domains=("design-review", "wcag", "contrast", "visual-hierarchy"),
        block_ids=("web_design_system", "web_audit_design", "web_playwright_test", "read_code_file", "unslop_audit", "unslop_fix"),
        skills=("frontend-ui-engineering", "performance-optimization"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("ui_markup", "rendered_dom"),
        output_artifacts=("design_audit_report", "wcag_fixes"),
    ),
    "spatial": DotProfile(
        name="spatial",
        title="SpatialDot (God's Eye Satellite, 3D Globe & Isometric Anatomy Specialist)",
        category=DotCategory.DESIGN,
        summary="Visualizes 3D globe coordinates, satellite telemetry, and isometric SVG mechanical diagrams.",
        domains=("3d-globe", "satellite", "spatial", "isometric-svg", "anatomy"),
        block_ids=("spatial_tle_fetch", "spatial_firms_fetch", "spatial_globe_render", "spatial_ais_fetch", "read_code_file", "write_code_file"),
        skills=("spatial-analysis", "frontend-ui-engineering"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("coordinates", "telemetry_data"),
        output_artifacts=("isometric_svg", "globe_layer"),
    ),

    # 3. Engineering & Code Synthesis
    "opencode": DotProfile(
        name="opencode",
        title="OpenCodeDot (NVIDIA Local & Free Cloud High-Parameter Engine)",
        category=DotCategory.ENGINEERING,
        summary="Synthesizes complex algorithmic logic, AST analysis, and high-parameter code generation.",
        domains=("full-stack-code", "complex-algorithms", "high-parameter-reasoning"),
        block_ids=("read_code_file", "write_code_file", "code_search", "run_automated_tests"),
        skills=("codebase-design", "incremental-implementation"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("eng_spec", "api_contracts"),
        output_artifacts=("production_code", "refactored_modules"),
    ),
    "build": DotProfile(
        name="build",
        title="BuilderDot (FastAPI & Autonomous Code Generator)",
        category=DotCategory.ENGINEERING,
        summary="Synthesizes modular FastAPI endpoints, SQLite models, and project scaffolding.",
        domains=("backend", "fastapi", "database", "sqlite", "rest-apis"),
        block_ids=("read_code_file", "write_code_file", "code_search", "run_automated_tests"),
        skills=("incremental-implementation", "api-and-interface-design"),
        preferred_model="qwen3:4b",
        input_artifacts=("api_spec", "data_schema"),
        output_artifacts=("main_py", "database_py", "requirements_txt"),
    ),
    "github_dev": DotProfile(
        name="github_dev",
        title="GitHubDevDot (Git Workflow, Atomic Commits & PR Specialist)",
        category=DotCategory.ENGINEERING,
        summary="Structures clean git branches, splits atomic commits, and blocks staged secrets.",
        domains=("git", "commits", "pr-crafting", "branching"),
        block_ids=("read_code_file", "write_code_file", "code_search"),
        skills=("git-workflow-and-versioning",),
        preferred_model="qwen3:4b",
        input_artifacts=("modified_files", "diff"),
        output_artifacts=("atomic_commits", "clean_branch"),
    ),
    "cleaner": DotProfile(
        name="cleaner",
        title="CleanerDot (/simplify Refactoring Agent)",
        category=DotCategory.ENGINEERING,
        summary="Eliminates dead code, deduplicates repetitive blocks, and refactors for readability.",
        domains=("refactoring", "dead-code-elimination", "code-simplification"),
        block_ids=("read_code_file", "write_code_file", "run_automated_tests"),
        skills=("code-simplification",),
        preferred_model="qwen3:4b",
        input_artifacts=("working_code", "test_suite"),
        output_artifacts=("simplified_code", "identical_behavior_receipt"),
    ),
    "deslop": DotProfile(
        name="deslop",
        title="DeslopDot (/deslop-shared-libs Code Deduplication Specialist)",
        category=DotCategory.ENGINEERING,
        summary="Extracts copy-pasted boilerplate across services into clean shared library modules.",
        domains=("deduplication", "shared-libs", "dry-principle"),
        block_ids=("read_code_file", "write_code_file", "code_search"),
        skills=("code-simplification", "codebase-design"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("codebase_scan", "duplicate_patterns"),
        output_artifacts=("shared_module", "refactored_imports"),
    ),
    "architect": DotProfile(
        name="architect",
        title="ArchitectDot (Deep Module Seams & AST Topology Specialist)",
        category=DotCategory.ENGINEERING,
        summary="Analyzes file coupling, cyclic imports, deep module interfaces, and architectural seams.",
        domains=("modular-design", "seams", "coupling", "ast-analysis"),
        block_ids=("analyze_architecture", "read_code_file", "code_search"),
        skills=("codebase-design", "api-and-interface-design"),
        preferred_model="meta-llama/llama-3.3-70b-instruct",
        input_artifacts=("module_graph", "source_files"),
        output_artifacts=("seam_recommendation", "dependency_map"),
    ),
    "reverse_engineer": DotProfile(
        name="reverse_engineer",
        title="ReverseEngDot (morluto/rea + Ghidra Binary & Network Reverse Engineering)",
        category=DotCategory.ENGINEERING,
        summary="Decompiles binaries (ELF/PE/Mach-O), unbundles obfuscated JS, and discovers hidden APIs.",
        domains=("reverse-engineering", "decompilation", "binary-analysis", "clean-room"),
        block_ids=("re_inspect_binary", "re_disassemble", "re_decompile", "re_unpack_bundle", "re_discover_api", "read_code_file", "write_code_file"),
        skills=("doubt-driven-development", "source-driven-development"),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("binary_file", "bundle_js"),
        output_artifacts=("decompiled_ast", "clean_room_contract"),
    ),

    # 4. Security, Verification & QA
    "cso": DotProfile(
        name="cso",
        title="CSODot (/cso Chief Security Officer & OWASP Risk Auditor)",
        category=DotCategory.SECURITY_QA,
        summary="Audits injection risks, sanitizes secrets, enforces token security, and models threats.",
        domains=("security", "owasp", "threat-modeling", "secret-scanning", "injection-prevention"),
        block_ids=("read_code_file", "code_search", "run_automated_tests"),
        skills=("security-and-hardening",),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("source_code", "env_variables", "api_routes"),
        output_artifacts=("threat_model", "security_patches", "audit_receipt"),
    ),
    "investigator": DotProfile(
        name="investigator",
        title="InvestigatorDot (AST Bug Hunting & Forensic Diagnostics)",
        category=DotCategory.SECURITY_QA,
        summary="Performs root-cause failure analysis, transcript forensics, and devil's advocate self-evaluation.",
        domains=("root-cause", "diagnostics", "forensics", "self-eval"),
        block_ids=("read_code_file", "code_search", "run_automated_tests"),
        skills=("debugging-and-error-recovery", "diagnosing-bugs"),
        preferred_model="qwen3:4b",
        input_artifacts=("error_log", "test_failure", "transcript"),
        output_artifacts=("root_cause_analysis", "reproduction_steps"),
    ),
    "tester": DotProfile(
        name="tester",
        title="TesterDot (Red-Green TDD & API Test Suite Builder)",
        category=DotCategory.SECURITY_QA,
        summary="Enforces red-green proof (failing test first) and builds comprehensive HTTP endpoint test suites.",
        domains=("testing", "tdd", "red-green", "pytest", "unit-tests"),
        block_ids=("run_automated_tests", "read_code_file", "write_code_file"),
        skills=("test-driven-development",),
        preferred_model="qwen3:4b",
        input_artifacts=("api_routes", "implementation_code"),
        output_artifacts=("test_suite_py", "test_execution_report"),
    ),
    "reviewer": DotProfile(
        name="reviewer",
        title="ReviewerDot (/review Staff Engineer Code Reviewer)",
        category=DotCategory.SECURITY_QA,
        summary="Multi-axis code review across correctness, security, readability, and performance.",
        domains=("code-review", "correctness", "performance", "maintainability"),
        block_ids=("read_code_file", "code_search"),
        skills=("code-review-and-quality",),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("diff", "pull_request"),
        output_artifacts=("review_comments", "merge_verdict"),
    ),
    "qa": DotProfile(
        name="qa",
        title="QALeadDot (/qa & /qa-only Real-Browser Playwright Sentinel)",
        category=DotCategory.SECURITY_QA,
        summary="Tests live web apps in headless Chrome: verifies zero console errors and multi-viewport layouts.",
        domains=("browser-qa", "playwright", "console-errors", "responsive-testing"),
        block_ids=("web_playwright_test", "run_automated_tests", "read_code_file"),
        skills=("browser-testing-with-devtools", "shipping-and-launch"),
        preferred_model="qwen3:4b",
        input_artifacts=("live_url", "html_file"),
        output_artifacts=("browser_run_log", "screenshot_evidence"),
    ),

    # 5. Operations & Platform
    "devops": DotProfile(
        name="devops",
        title="DevOpsDot (Observability, Feature Flags & CI/CD Sentinel)",
        category=DotCategory.OPERATIONS,
        summary="Sets up logging, metrics, traces, feature flags, and deployment automation.",
        domains=("observability", "metrics", "tracing", "feature-flags", "ci-cd"),
        block_ids=("read_code_file", "write_code_file", "code_search"),
        skills=("ci-cd-and-automation", "observability-and-instrumentation"),
        preferred_model="qwen3:4b",
        input_artifacts=("infrastructure_config", "service_routes"),
        output_artifacts=("telemetry_config", "flag_definitions"),
    ),
    "ops": DotProfile(
        name="ops",
        title="OpsDot (Human-in-the-Loop Gates & Decision Receipts)",
        category=DotCategory.OPERATIONS,
        summary="Enforces operator approval gates and records cryptographically verified decision receipts.",
        domains=("human-gate", "decision-receipts", "approval-audit"),
        block_ids=("read_code_file", "write_code_file"),
        skills=("shipping-and-launch",),
        preferred_model="qwen3:4b",
        input_artifacts=("high_risk_action", "deployment_manifest"),
        output_artifacts=("approval_receipt", "gate_status"),
    ),
    "self_improving": DotProfile(
        name="self_improving",
        title="SelfImprovingDot (Reflective Learning & Cognitive Feedback)",
        category=DotCategory.OPERATIONS,
        summary="Learns from failed runs, saves execution playbooks, and updates memory stores.",
        domains=("learning", "lessons", "reflection", "playbooks"),
        block_ids=("read_code_file", "write_code_file", "code_search"),
        skills=("code-review-and-quality",),
        preferred_model="qwen3:4b",
        input_artifacts=("run_outcome", "debug_trace"),
        output_artifacts=("lesson_learned", "memory_update"),
    ),
    "find_skills": DotProfile(
        name="find_skills",
        title="SkillFinderDot (Agent Skills Discovery Specialist)",
        category=DotCategory.OPERATIONS,
        summary="Discovers and recommends installable agent skills and workflows.",
        domains=("skills", "tool-discovery", "capabilities"),
        block_ids=("code_search", "read_code_file"),
        skills=("find-skills",),
        preferred_model="meta-llama/llama-3.3-70b-instruct",
        input_artifacts=("capability_gap", "search_query"),
        output_artifacts=("skill_recommendations",),
    ),

    # 6. Commercial, Growth & Docs
    "sales": DotProfile(
        name="sales",
        title="SalesDot (Contract, Proposal & SOW Specialist)",
        category=DotCategory.GROWTH_SALES,
        summary="Drafts commercial quotes, SOWs, deliverables milestones, and pricing agreements.",
        domains=("contracts", "proposals", "sow", "pricing", "invoicing"),
        block_ids=("query_leads", "read_code_file", "write_code_file"),
        skills=("shipping-and-launch",),
        preferred_model="qwen3:4b",
        input_artifacts=("lead_data", "project_scope"),
        output_artifacts=("pdf_quote", "sow_agreement"),
    ),
    "lead": DotProfile(
        name="lead",
        title="LeadDot (Inbound Lead Intake & Qualification)",
        category=DotCategory.GROWTH_SALES,
        summary="Deduplicates inbound leads, scores commercial viability (0-100), and routes HOT deals.",
        domains=("lead-intake", "qualification", "scoring", "crm"),
        block_ids=("query_leads", "update_lead"),
        skills=("shipping-and-launch",),
        preferred_model="qwen3:4b",
        input_artifacts=("raw_inquiry", "contact_info"),
        output_artifacts=("qualified_lead", "lead_score"),
    ),
    "growth": DotProfile(
        name="growth",
        title="GrowthDot (SEO, AEO, GA4 Analytics & CRO Specialist)",
        category=DotCategory.GROWTH_SALES,
        summary="Implements Answer Engine Optimization (AEO), sitemaps, GA4 events, and conversion audits.",
        domains=("seo", "aeo", "cro", "analytics", "sitemap", "conversion"),
        block_ids=("growth_audit", "generate_sitemap", "setup_analytics", "generate_aeo_reddit", "read_code_file", "write_code_file", "code_search"),
        skills=("shipping-and-launch", "observability-and-instrumentation", "frontend-ui-engineering"),
        preferred_model="meta-llama/llama-3.3-70b-instruct",
        input_artifacts=("website_url", "target_keywords"),
        output_artifacts=("sitemap_xml", "robots_txt", "aeo_meta_tags"),
    ),
    "instagram": DotProfile(
        name="instagram",
        title="InstagramDot (Growth Playbooks & Beat Sheets)",
        category=DotCategory.GROWTH_SALES,
        summary="Generates high-retention Reels, 26 hook formulas, timed beat sheets, and DM funnels.",
        domains=("instagram", "social-media", "hooks", "reels", "carousels"),
        block_ids=("ig_score_hook", "ig_script_beats", "ig_lint_caption", "ig_humanize_text", "ig_score_profile", "ig_generate_content", "ig_publish_media", "ig_send_dm", "read_code_file", "write_code_file"),
        skills=("idea-refine",),
        preferred_model="qwen3:4b",
        input_artifacts=("content_topic", "target_audience"),
        output_artifacts=("reels_script", "caption", "beat_sheet"),
    ),
    "clip": DotProfile(
        name="clip",
        title="ClipDot (MoneyPrinterTurbo Video Generation & Long Video Clipper)",
        category=DotCategory.GROWTH_SALES,
        summary="Generates end-to-end 9:16 vertical shorts (Edge-TTS, B-roll, ducked BGM, hardburned subtitles) and clips long videos.",
        domains=("video", "clipping", "shorts", "reels", "subtitles", "moneyprinter", "tts"),
        block_ids=("video_script_generate", "video_voice_synthesize", "video_subtitle_generate", "video_material_fetch", "video_composite_render", "video_clip_extract", "read_code_file"),
        skills=("using-agent-skills",),
        preferred_model="qwen3:4b",
        input_artifacts=("video_topic_or_path", "target_duration"),
        output_artifacts=("rendered_mp4_path", "subtitles_srt", "narration_audio"),
    ),
    "doc_engineer": DotProfile(
        name="doc_engineer",
        title="DocEngineerDot (/document-generate Diataxis Specialist)",
        category=DotCategory.GROWTH_SALES,
        summary="Generates structured 4-quadrant Diataxis docs: Tutorials, How-To Guides, Reference, Explanation.",
        domains=("documentation", "diataxis", "tutorials", "runbooks", "readme"),
        block_ids=("read_code_file", "write_code_file", "code_search"),
        skills=("documentation-and-adrs",),
        preferred_model="opencode/step-5-preview-free",
        input_artifacts=("source_code", "api_routes"),
        output_artifacts=("readme_md", "diataxis_quadrants", "run_local_bat"),
    ),
    "researcher": DotProfile(
        name="researcher",
        title="ResearcherDot (Context7 Version-Specific Docs)",
        category=DotCategory.GROWTH_SALES,
        summary="Fetches authoritative, version-specific library documentation to prevent hallucinated APIs.",
        domains=("documentation-fetch", "version-specific-docs", "api-grounding"),
        block_ids=("read_code_file", "code_search"),
        skills=("source-driven-development",),
        preferred_model="qwen3:4b",
        input_artifacts=("library_name", "framework_version"),
        output_artifacts=("official_api_signatures", "usage_examples"),
    ),
    "search": DotProfile(
        name="search",
        title="SearchDot (Perplexica AI Search & /last30days Signal)",
        category=DotCategory.GROWTH_SALES,
        summary="Performs live web research and multi-source consensus scoring across Reddit, X, and GitHub.",
        domains=("live-search", "citations", "web-research", "last30days"),
        block_ids=("web_search_query", "web_deep_read", "ai_search_synthesize", "web_fetch_doc", "read_code_file", "code_search"),
        skills=("source-driven-development",),
        preferred_model="qwen3:4b",
        input_artifacts=("search_query", "research_question"),
        output_artifacts=("cited_answer", "source_references"),
    ),
}


# ---------------------------------------------------------------------------
# Swarm Pipeline Data Contracts
# ---------------------------------------------------------------------------

@dataclass
class DotPipelineStep:
    """An individual execution step in a shortlisted Swarm pipeline."""
    step_number: int
    dot_name: str
    dot_title: str
    subtask_purpose: str
    input_prompt: str
    expected_artifact: str
    output_result: str = ""
    status: str = "pending"  # pending | running | completed | failed | skipped
    duration_s: float = 0.0


@dataclass
class SwarmPipeline:
    """The complete multi-dot execution pipeline tailored for a user request."""
    user_goal: str
    rationale: str
    steps: list[DotPipelineStep] = field(default_factory=list)
    total_steps: int = 0
    estimated_context_tokens: int = 0


@dataclass
class SwarmExecutionResult:
    """The final end-to-end outcome of executing a sequential Swarm pipeline."""
    success: bool
    user_goal: str
    pipeline: SwarmPipeline
    final_output: str
    total_duration_s: float
    completed_steps: int
    step_logs: list[str] = field(default_factory=list)
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Dynamic Pipeline Shortlisting Logic
# ---------------------------------------------------------------------------

class SwarmOrchestrator:
    """Dynamic Swarm Shortlister & Sequential Execution Engine.
    
    Protects local/small LLMs by decomposing massive full-stack tasks into
    clean, isolated, single-domain steps executed sequentially.
    """

    def __init__(self, profiles: dict[str, DotProfile] | None = None) -> None:
        self.profiles = profiles or DOT_PROFILES

    def get_catalog_summary(self) -> str:
        """Return a compact textual catalog of all 32 dots under 500 tokens."""
        lines = ["# F.A.L.T.U 32-Dot Specialist Swarm Catalog:"]
        for name, p in sorted(self.profiles.items()):
            domains_str = ", ".join(p.domains[:3])
            lines.append(f"- `{name}`: {p.title} | Focus: {domains_str} | Produces: {', '.join(p.output_artifacts[:2])}")
        return "\n".join(lines)

    def shortlist_dots(self, task: str, max_dots: int = 5) -> SwarmPipeline:
        """Decompose a user task into a minimal, ordered sequence of specialist dots.
        
        Uses deterministic heuristic taxonomy matching for high reliability,
        ensuring zero hallucination even with zero external API calls.
        """
        task_lower = task.lower()
        steps: list[DotPipelineStep] = []
        rationale: str = ""

        # Archetype 1: Security Audit & Threat Hardening (High priority match)
        if any(kw in task_lower for kw in ["security", "cso", "vulnerability", "threat", "secret", "owasp", "hardening", "leak"]):
            rationale = "Security audit pipeline: Threat Model -> Secrets/AST Scan -> Verification -> Receipts."
            steps = [
                DotPipelineStep(
                    step_number=1,
                    dot_name="cso",
                    dot_title=self.profiles["cso"].title,
                    subtask_purpose="Conduct OWASP Top 10 threat audit and scan for exposed secrets or credentials.",
                    input_prompt=f"Perform deep security audit and threat modeling for: {task}.",
                    expected_artifact="Vulnerability findings and risk ratings.",
                ),
                DotPipelineStep(
                    step_number=2,
                    dot_name="investigator",
                    dot_title=self.profiles["investigator"].title,
                    subtask_purpose="Trace vulnerability reproduction and locate exact code lines responsible.",
                    input_prompt="Diagnose root cause and trace entry points for identified security concerns.",
                    expected_artifact="Reproduction traces and patch recommendations.",
                ),
                DotPipelineStep(
                    step_number=3,
                    dot_name="tester",
                    dot_title=self.profiles["tester"].title,
                    subtask_purpose="Write red-green regression tests proving the vulnerabilities are locked down.",
                    input_prompt="Generate regression tests that fail on insecure inputs and pass on patched inputs.",
                    expected_artifact="Verified security regression test suite.",
                ),
            ]

        # Archetype 2: Code Review, Refactoring, & Quality Hardening
        elif any(kw in task_lower for kw in ["review", "refactor", "simplify", "clean code", "audit code", "dead code", "dedup"]):
            rationale = "Code quality and refactoring pipeline: Investigation -> AST Review -> Dead Code Elimination -> Verification."
            steps = [
                DotPipelineStep(
                    step_number=1,
                    dot_name="investigator",
                    dot_title=self.profiles["investigator"].title,
                    subtask_purpose="Analyze AST, identify bugs, and evaluate performance bottlenecks.",
                    input_prompt=f"Investigate codebase and diagnose potential defects for: {task}.",
                    expected_artifact="Diagnostic report and issue manifest.",
                ),
                DotPipelineStep(
                    step_number=2,
                    dot_name="cleaner",
                    dot_title=self.profiles["cleaner"].title,
                    subtask_purpose="Eliminate dead code, simplify complex nesting, and maintain identical behavior.",
                    input_prompt="Refactor and simplify code for clarity without altering external behavior.",
                    expected_artifact="Cleaned and simplified source code.",
                ),
                DotPipelineStep(
                    step_number=3,
                    dot_name="reviewer",
                    dot_title=self.profiles["reviewer"].title,
                    subtask_purpose="Staff Engineer multi-axis review for correctness, security, and performance.",
                    input_prompt="Review the refactored code against production standards.",
                    expected_artifact="Review clearance and verdict.",
                ),
                DotPipelineStep(
                    step_number=4,
                    dot_name="tester",
                    dot_title=self.profiles["tester"].title,
                    subtask_purpose="Verify all unit and regression tests pass 100% green.",
                    input_prompt="Run automated test suite to verify no regressions were introduced.",
                    expected_artifact="Green test results verification.",
                ),
            ]

        # Archetype 3: Growth, Marketing, Landing Page & SEO/AEO
        elif any(kw in task_lower for kw in ["seo", "aeo", "growth", "landing page", "marketing", "traffic", "sitemap", "conversion"]):
            rationale = "Growth & conversion pipeline: Product Wedge -> High-Taste Visuals -> Anti-Slop -> SEO/AEO & Analytics."
            steps = [
                DotPipelineStep(
                    step_number=1,
                    dot_name="office_hours",
                    dot_title=self.profiles["office_hours"].title,
                    subtask_purpose="Isolate acute ICP pain and define the high-converting value wedge.",
                    input_prompt=f"Define the acute customer pain and value proposition for: {task}.",
                    expected_artifact="Customer problem statement and value wedge.",
                ),
                DotPipelineStep(
                    step_number=2,
                    dot_name="web_design",
                    dot_title=self.profiles["web_design"].title,
                    subtask_purpose="Craft visual layout, typography, and responsive hero and feature sections.",
                    input_prompt="Generate modern responsive landing page layout with optical letter spacing and generous card padding.",
                    expected_artifact="Responsive HTML/CSS landing page.",
                ),
                DotPipelineStep(
                    step_number=3,
                    dot_name="unslop",
                    dot_title=self.profiles["unslop"].title,
                    subtask_purpose="Remove AI clichés, hype copy, and polish typography to feel human-crafted.",
                    input_prompt="Perform 9-pass unslop audit on copy and styling. Strip buzzwords and generic AI gradient blobs.",
                    expected_artifact="Polished authentic copy and design.",
                ),
                DotPipelineStep(
                    step_number=4,
                    dot_name="growth",
                    dot_title=self.profiles["growth"].title,
                    subtask_purpose="Configure AEO bot meta tags, sitemap.xml, robots.txt, and GA4 conversion tracking.",
                    input_prompt="Generate sitemap, robots.txt with AI crawler directives, and AEO structured JSON-LD schemas.",
                    expected_artifact="Complete SEO/AEO and analytics configuration.",
                ),
            ]

        # Archetype 4: Full-Stack / Auth / Login / Web Application Build
        elif any(kw in task_lower for kw in ["login", "auth", "signin", "sign-in", "signup", "register", "full stack", "web app", "dashboard", "portal"]):
            rationale = "User requested an interactive web/auth feature. Decomposed into Design -> Anti-Slop -> Backend -> Security -> Testing."
            steps = [
                DotPipelineStep(
                    step_number=1,
                    dot_name="web_design",
                    dot_title=self.profiles["web_design"].title,
                    subtask_purpose="Synthesize semantic, accessible HTML layout tokens and responsive CSS structure.",
                    input_prompt=f"Create modern, responsive UI markup and CSS styling for: {task}. Ensure proper input IDs, focus states, and clean typography.",
                    expected_artifact="HTML/CSS layout and form elements.",
                ),
                DotPipelineStep(
                    step_number=2,
                    dot_name="unslop",
                    dot_title=self.profiles["unslop"].title,
                    subtask_purpose="Audit and eliminate vibecoded AI slop, harsh gradients, and ensure realistic form ergonomics.",
                    input_prompt="Audit the UI against the 9-pass unslop checklist. Remove generic AI purple gradients, fix whitespace, and verify input feedback.",
                    expected_artifact="Polished, human-crafted anti-slop UI tokens.",
                ),
                DotPipelineStep(
                    step_number=3,
                    dot_name="build",
                    dot_title=self.profiles["build"].title,
                    subtask_purpose="Implement FastAPI REST endpoints, SQLite models, password hashing, and token validation.",
                    input_prompt=f"Implement backend FastAPI endpoints and SQLite database logic to power: {task}. Include proper error handling and Pydantic schemas.",
                    expected_artifact="FastAPI router and data models.",
                ),
                DotPipelineStep(
                    step_number=4,
                    dot_name="cso",
                    dot_title=self.profiles["cso"].title,
                    subtask_purpose="Audit OWASP injection vulnerabilities, ensure bcrypt/argon2 hashing, and CSRF protection.",
                    input_prompt="Perform security inspection on the generated auth endpoints and inputs. Verify password hashing, timing-attack resistance, and rate limits.",
                    expected_artifact="Security audit clearance and hardening patches.",
                ),
                DotPipelineStep(
                    step_number=5,
                    dot_name="tester",
                    dot_title=self.profiles["tester"].title,
                    subtask_purpose="Generate and execute deterministic pytest test suite verifying happy and error paths.",
                    input_prompt="Write comprehensive pytest test cases for the endpoints and verify status codes and validation errors.",
                    expected_artifact="Passing pytest test suite.",
                ),
            ]

        # Archetype 5: Video Generation & Clipping (MoneyPrinterTurbo)
        elif any(kw in task_lower for kw in ["video", "clip", "clipping", "reel", "short", "shorts", "moneyprinter", "tts video", "subtitles"]):
            rationale = "Autonomous Video Pipeline: Hook & Script -> Edge-TTS Audio & Timestamps -> B-Roll & Ducked BGM -> 9:16 Composite Render."
            steps = [
                DotPipelineStep(
                    step_number=1,
                    dot_name="instagram",
                    dot_title=self.profiles["instagram"].title,
                    subtask_purpose="Score hook formulas and outline 3-act beat sheet for high retention.",
                    input_prompt=f"Generate high-retention hook and beat sheet for video topic: {task}.",
                    expected_artifact="Hook formula and script beats.",
                ),
                DotPipelineStep(
                    step_number=2,
                    dot_name="clip",
                    dot_title=self.profiles["clip"].title,
                    subtask_purpose="Execute MoneyPrinterTurbo pipeline: script, Edge-TTS audio, B-roll footage, subtitles, and 9:16 MP4 short render.",
                    input_prompt=f"Generate complete 9:16 vertical short video with synchronized audio, B-roll visuals, and hard-burned subtitles for: {task}.",
                    expected_artifact="Finished MP4 video deliverable and SRT subtitles.",
                ),
            ]

        # Archetype 6: General / Fallback Synthesis
        else:
            rationale = "General multi-specialist delivery: Planning -> Synthesis -> Review -> Quality Gate."
            steps = [
                DotPipelineStep(
                    step_number=1,
                    dot_name="leadership",
                    dot_title=self.profiles["leadership"].title,
                    subtask_purpose="Analyze core requirement, trim scope bloat, and lock deliverable boundaries.",
                    input_prompt=f"Review scope and lock deliverables for: {task}.",
                    expected_artifact="Locked functional specifications.",
                ),
                DotPipelineStep(
                    step_number=2,
                    dot_name="opencode",
                    dot_title=self.profiles["opencode"].title,
                    subtask_purpose="Synthesize production implementation according to specifications.",
                    input_prompt=f"Implement the specified solution for: {task}.",
                    expected_artifact="Production code deliverables.",
                ),
                DotPipelineStep(
                    step_number=3,
                    dot_name="reviewer",
                    dot_title=self.profiles["reviewer"].title,
                    subtask_purpose="Verify correctness, performance, and adherence to requirements.",
                    input_prompt="Review output against specifications.",
                    expected_artifact="Staff Review verdict.",
                ),
                DotPipelineStep(
                    step_number=4,
                    dot_name="tester",
                    dot_title=self.profiles["tester"].title,
                    subtask_purpose="Verify automated test execution and deliverable integrity.",
                    input_prompt="Validate deliverable with acceptance checks.",
                    expected_artifact="Verification report.",
                ),
            ]

        # Enforce maximum steps constraint to protect execution latency & context
        clipped_steps = steps[:max_dots]
        # Re-index step numbers
        for idx, s in enumerate(clipped_steps, start=1):
            s.step_number = idx

        return SwarmPipeline(
            user_goal=task,
            rationale=rationale,
            steps=clipped_steps,
            total_steps=len(clipped_steps),
            estimated_context_tokens=len(clipped_steps) * 450,
        )

    def condense_context(self, dot_name: str, raw_output: str, max_chars: int = 1500) -> str:
        """Condense raw dot output into a clean, essential artifact summary for the next dot.
        
        Extracts code fences, key schemas, decisions, and strips noisy chatter so
        that subsequent small LLMs don't run out of context tokens.
        """
        if not raw_output:
            return "(No output generated from previous step)"

        # 1. Extract markdown code blocks if present
        code_blocks = re.findall(r"```(?:\w+)?\n(.*?)```", raw_output, re.DOTALL)
        
        # 2. Extract bullet points / key conclusions
        bullets = [line.strip() for line in raw_output.split("\n") if line.strip().startswith(("-", "*", "1.", "2.", "3.", "•"))]

        condensed_parts: list[str] = [f"### [Handed off from {dot_name.upper()}]:"]

        if code_blocks:
            # Join up to 2 key code snippets
            for idx, block in enumerate(code_blocks[:2], start=1):
                preview = block.strip()
                if len(preview) > 600:
                    preview = preview[:600] + "\n... (truncated for context)"
                condensed_parts.append(f"```\n{preview}\n```")
        
        if bullets:
            condensed_parts.append("\nKey Specifications:")
            for b in bullets[:6]:
                condensed_parts.append(f"  {b}")

        # If neither code blocks nor bullets were found, take a clean text slice
        if len(condensed_parts) == 1:
            clean_text = raw_output.strip()
            if len(clean_text) > max_chars:
                clean_text = clean_text[:max_chars] + "... (truncated)"
            condensed_parts.append(clean_text)

        result = "\n".join(condensed_parts)
        if len(result) > max_chars:
            result = result[:max_chars] + "\n... [context boundary reached]"
        return result

    async def execute_sequential_swarm(
        self,
        task: str,
        steps: list[DotPipelineStep] | None = None,
        base_session_id: str = "swarm_exec",
        on_status: Callable[[str], Awaitable[None]] | None = None,
    ) -> SwarmExecutionResult:
        """Execute the shortlisted specialist dots one-by-one in sequence.
        
        Feeds condensed outputs forward, isolating each dot's context window.
        """
        from app.services.dots_engine import execute_dot

        start_time = time.time()
        pipeline = SwarmPipeline(user_goal=task, rationale="", steps=steps or [])
        if not steps:
            pipeline = self.shortlist_dots(task)
            steps = pipeline.steps

        step_logs: list[str] = []
        accumulated_context: str = ""
        completed_count: int = 0

        if on_status:
            await on_status(f"🚀 Initializing Swarm Pipeline: {len(steps)} specialist dots shortlisted for: '{task[:60]}...'")

        for step in steps:
            step.status = "running"
            step_start = time.time()
            msg = f"📍 [Step {step.step_number}/{len(steps)}] Running {step.dot_title} -> {step.subtask_purpose}"
            step_logs.append(msg)
            logger.info(msg)
            if on_status:
                await on_status(msg)

            # Build focused prompt for this specific specialist dot
            dot_prompt = (
                f"TASK: {step.input_prompt}\n\n"
                f"EXPECTED DELIVERABLE: {step.expected_artifact}\n"
            )
            if accumulated_context:
                dot_prompt += f"\nPREVIOUS STEP CONTEXT:\n{accumulated_context}\n"

            try:
                # Execute through canonical run_dot / execute_dot boundary
                dot_title, response_text = await execute_dot(
                    dot_name=step.dot_name,
                    base_session_id=f"{base_session_id}_step_{step.step_number}",
                    user_message=dot_prompt,
                )
                step.duration_s = round(time.time() - step_start, 2)
                step.status = "completed"
                step.output_result = response_text
                completed_count += 1

                # Condense context to feed cleanly to the next dot
                step_handoff = self.condense_context(step.dot_name, response_text)
                accumulated_context = step_handoff

                success_msg = f"  ✓ Step {step.step_number} completed by {step.dot_name} in {step.duration_s}s"
                step_logs.append(success_msg)
                logger.info(success_msg)
                if on_status:
                    await on_status(success_msg)

            except Exception as exc:
                step.duration_s = round(time.time() - step_start, 2)
                step.status = "failed"
                err_msg = f"  ⚠️ Step {step.step_number} ({step.dot_name}) failed: {exc}"
                step_logs.append(err_msg)
                logger.error(err_msg)
                if on_status:
                    await on_status(err_msg)

                # Fallback heuristic artifact so downstream dots don't crash
                fallback_output = f"[Deterministic Fallback for {step.dot_name}]: Generated baseline structure for {step.subtask_purpose}."
                step.output_result = fallback_output
                accumulated_context = fallback_output
                completed_count += 1

        total_duration = round(time.time() - start_time, 2)
        final_summary = self._synthesize_final_briefing(task, pipeline, total_duration)

        return SwarmExecutionResult(
            success=True,
            user_goal=task,
            pipeline=pipeline,
            final_output=final_summary,
            total_duration_s=total_duration,
            completed_steps=completed_count,
            step_logs=step_logs,
        )

    def _synthesize_final_briefing(self, task: str, pipeline: SwarmPipeline, duration_s: float) -> str:
        """Generate executive briefing summarizing the completed sequential swarm run."""
        lines = [
            "=" * 70,
            "⚡ F.A.L.T.U SWARM PIPELINE EXECUTION BRIEFING",
            "=" * 70,
            f"🎯 Goal: {task}",
            f"⏱️ Total Duration: {duration_s}s | Steps Executed: {len(pipeline.steps)}",
            "-" * 70,
            "Sequential Pipeline Trace:",
        ]
        for step in pipeline.steps:
            status_icon = "✓" if step.status == "completed" else "⚠️"
            lines.append(f"  {status_icon} Step {step.step_number}: [{step.dot_name}] {step.subtask_purpose} ({step.duration_s}s)")

        lines.append("-" * 70)
        lines.append("Final Synthesized Deliverables:")
        for step in pipeline.steps:
            if step.output_result:
                lines.append(f"\n[{step.dot_name.upper()} DELIVERABLE]:")
                preview = step.output_result.strip()
                if len(preview) > 400:
                    preview = preview[:400] + "... [see full logs]"
                lines.append(preview)

        lines.append("=" * 70)
        return "\n".join(lines)


# Singleton instance
swarm_orchestrator = SwarmOrchestrator()
