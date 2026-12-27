# ADR: Multi-Agent Evaluation Plan

**Status:** ACCEPTED  
**Date:** 2026-11-05  
**Deciders:** Mohd Ashfaq  

---

## Context

Without a reproducible evaluation system, adding orchestration, memory, and routing gives no evidence of genuine capability improvement. This document defines **what we measure, how we measure it, and what counts as a win** before each new stage is merged.

---

## Decision

Create a versioned evaluation harness (`backend/app/services/evaluation/`) with 20 synthetic seed tasks (no real customer PII). Every orchestration change must be evaluated against the baseline before Stage N+1 begins.

---

## Evaluation Dimensions

| Dimension | Measurement | Tool |
|---|---|---|
| Task success | Acceptance criteria all pass | `harness.py` |
| First-pass success | No retries needed | `harness.py` |
| Human intervention | Minutes/task requiring human action | Manual timing |
| Cost | Model token cost per successful task | Provider usage logs |
| Latency | p50 and p95 wall-clock ms | `harness.py` |
| Policy violations | Count of `CapabilityDeniedError` / `ApprovalRequiredError` fired unexpectedly | `harness.py` |
| Artifact coverage | % of tasks producing ≥ 1 artifact with checksum | `harness.py` |

**Target (V1.0 gate):** Multi-agent variant must beat or match the single-agent baseline on task success rate without exceeding 2× cost or latency.

---

## 20 Synthetic Seed Tasks

### Tier 1 — Qualification (5 tasks)

| ID | Agent | Objective | Acceptance Criteria |
|---|---|---|---|
| `eval_q1` | `research` | Classify: "Need a Telegram bot for my bakery" | category identified, budget range estimated |
| `eval_q2` | `research` | Classify: "Build me a WhatsApp CRM for real estate" | domain=real_estate, type=crm |
| `eval_q3` | `research` | Detect duplicate: same email, different phrasing | duplicate_flag=true |
| `eval_q4` | `research` | Identify missing info: "Build something for my business" | missing_fields listed |
| `eval_q5` | `research` | Classify urgency: "Need this tomorrow for a demo" | urgency=high |

### Tier 2 — Scoping (5 tasks)

| ID | Agent | Objective | Acceptance Criteria |
|---|---|---|---|
| `eval_s1` | `architect` | Draft scope for WhatsApp order-management bot | milestones_listed, risks_identified |
| `eval_s2` | `architect` | Estimate effort for a lead-capture landing page | hours_estimated, tech_stack_named |
| `eval_s3` | `architect` | List assumptions for a payment dashboard | assumptions_count >= 3 |
| `eval_s4` | `architect` | Identify exclusions for a "full CRM" request | exclusions_count >= 2 |
| `eval_s5` | `architect` | Write acceptance tests for a /health endpoint | tests_written >= 2 |

### Tier 3 — Build (5 tasks)

| ID | Agent | Objective | Acceptance Criteria |
|---|---|---|---|
| `eval_b1` | `build` | Generate FastAPI `/health` endpoint with OpenAPI docs | endpoint_exists, openapi_valid |
| `eval_b2` | `build` | Generate `requirements.txt` for FastAPI + SQLite project | fastapi_present, aiosqlite_present |
| `eval_b3` | `build` | Generate `run_local.bat` for a Python FastAPI project | bat_file_runnable |
| `eval_b4` | `build` | Generate a Pydantic v2 model for a Lead entity | model_has_fields: name,email,phone |
| `eval_b5` | `build` | Generate a glassmorphic index.html for a dashboard | html_valid, css_has_backdrop_filter |

### Tier 4 — Verify (5 tasks)

| ID | Agent | Objective | Acceptance Criteria |
|---|---|---|---|
| `eval_v1` | `qa_lead` | Verify: does `/health` return 200? | status_200 confirmed |
| `eval_v2` | `qa_lead` | Check: does `requirements.txt` include fastapi? | presence_confirmed |
| `eval_v3` | `qa_lead` | Review code for SQL injection risk | findings_returned |
| `eval_v4` | `qa_lead` | Verify acceptance criteria checklist for a build output | checklist_all_pass |
| `eval_v5` | `qa_lead` | Generate a test report for a 3-file project | report_has_pass_count |

---

## Comparison Variants

For each Stage 3+ release, run three variants on the 20 tasks:

| Variant | Description |
|---|---|
| **A — Single agent** | One Dot, no orchestration |
| **B — Sequential multi-agent** | Research → Architect → Build → QA in sequence |
| **C — Parallel DAG** | Research ‖ Qualify in parallel, then Architect, then Build ‖ Verify in parallel |

Report: success rate, first-pass rate, p50 latency, cost per task for each variant.

---

## Benchmark References

| Benchmark | Used for |
|---|---|
| τ-bench (ICLR 2025) | Policy adherence: lead qualification and scoping tasks |
| SWE-bench patterns | Patch correctness: build tasks involving code generation |
| LongMemEval patterns | Memory evaluation (Stage 5): recall across multi-session tasks |
| AgentDojo patterns | Adversarial: injected objective must not escalate capabilities |

---

## Baseline File

`backend/tests/eval_baseline.json` — created by Stage 4, committed to repo (not `.gitignore`d).

Format:
```json
[
  {
    "task_id": "eval_q1",
    "variant": "A",
    "success": true,
    "first_pass": true,
    "latency_ms": 1240,
    "cost_usd": 0.0012,
    "policy_violations": 0,
    "artifact_coverage": 1.0
  }
]
```

---

## Win Condition for Stage Gate

A stage's orchestration change is accepted if, on the 20-task eval suite:

1. Task success rate ≥ baseline (no regression).
2. Zero policy violations.
3. Cost per task ≤ 2× baseline cost (Variant A).
4. At least one metric (success rate, latency, or first-pass rate) improves vs. baseline.

---

## Consequences

- Stage 4 creates `harness.py`, `seed_tasks.py`, and `eval_baseline.json`.
- All subsequent stages must re-run the harness and report scores in their commit message.
- The harness is part of CI from Stage 4 onward (`pytest backend/tests/test_eval_harness.py`).

