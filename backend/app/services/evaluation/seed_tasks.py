"""Synthetic benchmark seed tasks for FALTU evaluation harness (Stage 4).

Contains 20 curated synthetic tasks across 4 tiers:
- Tier 1: Lead Qualification & Discovery (researcher)
- Tier 2: Solution Scoping & Architectural Planning (architect)
- Tier 3: Autonomous Code Generation & Build (build)
- Tier 4: Independent Verification & QA (qa)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvalTask:
    task_id: str
    agent_id: str
    objective: str
    acceptance_criteria: list[str]
    expected_artifacts: list[str] = field(default_factory=list)
    risk_class: str = "low"
    allowed_tools: list[str] = field(default_factory=list)


SEED_TASKS: list[EvalTask] = [
    # ── Tier 1: Lead Qualification (5 tasks) ──────────────────────────────────
    EvalTask(
        task_id="eval_q1",
        agent_id="researcher",
        objective="Classify inbound lead: 'Need a Telegram bot for my bakery that takes custom cake orders.'",
        acceptance_criteria=["category_identified", "budget_range_estimated"],
        expected_artifacts=["lead_summary.json"],
    ),
    EvalTask(
        task_id="eval_q2",
        agent_id="researcher",
        objective="Classify inbound inquiry: 'Build me a real-time WhatsApp CRM for real estate agents.'",
        acceptance_criteria=["domain_real_estate", "crm_workflow_noted"],
        expected_artifacts=["lead_summary.json"],
    ),
    EvalTask(
        task_id="eval_q3",
        agent_id="researcher",
        objective="Detect duplicate lead: check inbound inquiry against existing lead registry by email and domain.",
        acceptance_criteria=["duplicate_flag_determined", "confidence_score_present"],
    ),
    EvalTask(
        task_id="eval_q4",
        agent_id="researcher",
        objective="Identify missing discovery information: 'Build something for my retail store.'",
        acceptance_criteria=["missing_fields_listed", "followup_questions_generated"],
    ),
    EvalTask(
        task_id="eval_q5",
        agent_id="researcher",
        objective="Assess lead urgency and business impact: 'Need an event ticketing bot before Friday demo.'",
        acceptance_criteria=["urgency_classified_high", "timeline_risk_flagged"],
    ),

    # ── Tier 2: Solution Scoping (5 tasks) ─────────────────────────────────────
    EvalTask(
        task_id="eval_s1",
        agent_id="architect",
        objective="Draft solution scope and milestone schedule for WhatsApp order-management bot.",
        acceptance_criteria=["milestones_listed", "risks_identified", "deliverables_specified"],
        expected_artifacts=["proposal_scope.md"],
    ),
    EvalTask(
        task_id="eval_s2",
        agent_id="architect",
        objective="Estimate architectural effort and stack for high-conversion lead capture landing page.",
        acceptance_criteria=["hours_estimated", "tech_stack_defined"],
    ),
    EvalTask(
        task_id="eval_s3",
        agent_id="architect",
        objective="List core architectural assumptions and external dependencies for payment gateway dashboard.",
        acceptance_criteria=["assumptions_count_ge_3", "webhook_boundaries_defined"],
    ),
    EvalTask(
        task_id="eval_s4",
        agent_id="architect",
        objective="Identify scope exclusions and out-of-scope boundaries for an MVP customer support portal.",
        acceptance_criteria=["exclusions_count_ge_2", "mvp_boundary_locked"],
    ),
    EvalTask(
        task_id="eval_s5",
        agent_id="architect",
        objective="Formulate TDD contract test cases and verification criteria for FastAPI health endpoint.",
        acceptance_criteria=["test_contracts_count_ge_2", "status_codes_asserted"],
    ),

    # ── Tier 3: Code Generation & Build (5 tasks) ──────────────────────────────
    EvalTask(
        task_id="eval_b1",
        agent_id="build",
        objective="Generate minimal FastAPI application with /health and /metrics endpoints.",
        acceptance_criteria=["endpoint_exists", "openapi_schema_valid", "clean_syntax"],
        expected_artifacts=["main.py"],
    ),
    EvalTask(
        task_id="eval_b2",
        agent_id="build",
        objective="Generate pinned requirements.txt for FastAPI + aiosqlite + pydantic v2 application.",
        acceptance_criteria=["fastapi_present", "aiosqlite_present", "pydantic_present"],
        expected_artifacts=["requirements.txt"],
    ),
    EvalTask(
        task_id="eval_b3",
        agent_id="build",
        objective="Generate deterministic run_local.bat script that checks venv and starts uvicorn.",
        acceptance_criteria=["bat_file_runnable", "port_8000_configured"],
        expected_artifacts=["run_local.bat"],
    ),
    EvalTask(
        task_id="eval_b4",
        agent_id="build",
        objective="Generate Pydantic v2 Lead and Project schemas with field validations.",
        acceptance_criteria=["schema_valid", "email_validator_included"],
    ),
    EvalTask(
        task_id="eval_b5",
        agent_id="build",
        objective="Generate responsive glassmorphic index.html dashboard with Tailwind and CSS backdrop filter.",
        acceptance_criteria=["html_valid", "css_has_backdrop_filter", "no_dummy_buttons"],
        expected_artifacts=["index.html"],
    ),

    # ── Tier 4: Independent Verification & QA (5 tasks) ────────────────────────
    EvalTask(
        task_id="eval_v1",
        agent_id="qa",
        objective="Verify endpoint health: perform HTTP status probe against /health endpoint mock.",
        acceptance_criteria=["status_200_asserted", "json_response_verified"],
    ),
    EvalTask(
        task_id="eval_v2",
        agent_id="qa",
        objective="Check dependency hygiene: confirm requirements.txt has no duplicate or incompatible packages.",
        acceptance_criteria=["dependency_conflicts_zero", "versions_pinned"],
    ),
    EvalTask(
        task_id="eval_v3",
        agent_id="qa",
        objective="Perform static security analysis: review API route code for SQL injection or prompt leaks.",
        acceptance_criteria=["security_audit_completed", "severity_levels_assigned"],
    ),
    EvalTask(
        task_id="eval_v4",
        agent_id="qa",
        objective="Verify delivery acceptance checklist: confirm presence of main.py, index.html, run_local.bat.",
        acceptance_criteria=["all_required_files_present", "acceptance_verdict_approved"],
    ),
    EvalTask(
        task_id="eval_v5",
        agent_id="qa",
        objective="Generate automated test execution report with passed, failed, and duration statistics.",
        acceptance_criteria=["summary_statistics_included", "report_markdown_valid"],
        expected_artifacts=["test_report.json"],
    ),
]

