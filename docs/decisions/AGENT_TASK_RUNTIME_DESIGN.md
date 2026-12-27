# ADR: Agent Task Runtime Design

**Status:** ACCEPTED  
**Date:** 2026-11-05  
**Deciders:** Mohd Ashfaq  

---

## Context

FALTU has `run_dot()` as a proven single-Dot execution boundary and `workflow_graph` as the canonical lead business workflow. To enable multi-agent collaboration, we need a **task layer** that sits between the business workflow and individual Dot calls — without replacing either.

---

## Decision

Introduce a minimal typed task runtime as a new package `backend/app/services/agent_tasks/`. It wraps `run_dot()` with contracts, state, and evidence. It is called by a future `OrchestratorService` (Stage 3), which is itself called as a bounded node inside `workflow_graph`.

---

## Architectural Boundaries

```
workflow_graph (business workflow — not replaced)
    └── OrchestratorService (Stage 3 — bounded sub-service)
            └── task_runtime.execute_task()   ← Stage 2 scope
                    └── run_dot()              ← existing, not changed
```

**Invariants:**
- `workflow_graph` is never bypassed.
- `run_dot()` is the only entry point for single-Dot execution.
- The orchestrator cannot approve its own tasks.
- State transitions are validated and persisted transactionally.

---

## Task Request Contract

```json
{
  "task_id": "task_<12hex>",
  "root_task_id": "root_...",
  "parent_task_id": null,
  "project_id": "project_...",
  "agent_id": "research",
  "objective": "Classify inbound lead and produce requirements brief",
  "input_artifacts": ["artifact_..."],
  "dependencies": [],
  "acceptance_criteria": ["brief_contains_budget", "brief_contains_timeline"],
  "allowed_capabilities": ["repository.read", "artifact.write"],
  "risk_class": "medium",
  "max_steps": 12,
  "deadline_seconds": 900,
  "token_budget": 12000,
  "idempotency_key": "<uuid_hex>"
}
```

## Task Result Contract

```json
{
  "task_id": "task_...",
  "execution_id": "exec_...",
  "status": "completed",
  "outcome": {"brief": "...", "budget_range": "..."},
  "artifact_refs": ["artifact_..."],
  "acceptance_results": [{"criterion": "brief_contains_budget", "passed": true}],
  "unresolved": [],
  "error": null,
  "retryable": false,
  "model_used": "qwen3:4b",
  "tokens_used": 843
}
```

---

## Task State Machine

```
created → ready → running → waiting_approval
                           → waiting_input
                           → retry_scheduled → running
                                             → failed
                           → completed
                           → failed
                           → timed_out
waiting_approval → running (approved)
                 → cancelled (rejected)
waiting_input → running (input received)
```

**Rules:**
- Every transition is validated against `VALID_TRANSITIONS` before the DB write.
- A `completed` task must have at least one `AgentTaskAttempt` record with a `result_ref`.
- A `failed` task must have an `error` field explaining the failure.
- Retries do not duplicate external side effects (idempotency key enforced).

---

## Database Tables (additive-only, never drops/alters existing columns)

| Table | Purpose |
|---|---|
| `agent_tasks` | One row per task; owns status, risk, budgets, timestamps |
| `agent_task_events` | Append-only log of all state transitions and decisions |
| `agent_task_attempts` | One row per execution attempt; links to `dot_executions` |
| `agent_artifacts` | File references with checksum, type, sensitivity, provenance |

Stage 2 adds these four tables. `agent_task_dependencies` is deferred to Stage 3 when DAG scheduling is introduced.

---

## Idempotency

- Each `TaskRequest` carries a caller-supplied or auto-generated `idempotency_key`.
- If a request with a matching key already exists, the existing task is returned without re-execution.
- This prevents duplicate Dot calls on network retries.

---

## Retry Policy (inherits from `run_dot()`)

- Exactly 1 automatic retry for transient provider errors (timeout, 429, 5xx).
- Zero retries for validation, not-found, or authorization errors.
- After exhausting retries, task transitions to `failed` with `retryable: false`.

---

## Consequences

- Stage 2 adds ~4 files and ~200 lines of production code.
- No existing routes, models, or services are modified.
- Stage 3 (Orchestrator) depends on this runtime being green.

