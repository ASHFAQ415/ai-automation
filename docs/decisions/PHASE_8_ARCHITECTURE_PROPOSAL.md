# Phase 8 Architecture Proposal

**Status:** Proposal. Not started. Requires approval.
**Date:** 2026-11-03
**Depends on:** POST_RELIABILITY_AUDIT.md (blockers and open items) and MULTI_AGENT_READINESS.md (gates G1–G8).

---

## 1. Recommendation

Two sub-phases, in order:

1. **8A: Stabilize.** Clear the blockers. Add no new capability.
2. **8B: Task runtime.** Add a task layer over `run_dot()`. `run_dot()` stays the leaf executor.

Autonomous agents are out of scope for Phase 8.

## 2. Phase 8A: Stabilize

| Item | Acceptance |
|---|---|
| Resolve the telemetry contract (audit section 6) | The full suite has no telemetry failures. |
| Remove the `dag_engine` import from `graph/engine.py:218` and `graph/__init__.py:2`. Move `BlockDAG` to a non-deprecated module. | `grep` finds no `dag_engine` import in `app/`. ADR-002 is updated. |
| Wire sandbox promotion with its own approval, or document it as a manual step | A test covers promotion with and without approval. |
| Validate `session_id` with an allowlist pattern | A test shows that `../x` and absolute paths return 422. |
| Separate approval creation from approval use, or document the single-operator exception | The decision is recorded. If separated, a test shows that a requester cannot approve their own write. |
| `TEST_MODE` branches fail closed | A test shows that with `TEST_MODE=false`, no branch skips auth, payment verification, or build verification. |
| CI blocks on security scans, or each exception is recorded | A CI run is linked. |
| Re-run the full suite and update all counts | Counts in the docs match the run. |

Estimate: 3–5 days part-time (rough).

## 3. Phase 8B: Task runtime

### 3.1 Data model (proposed)

**`task_runs`**
- `id`, `root_id`, `parent_id` (nullable)
- `dot_name`, `status` (`queued`, `running`, `completed`, `failed`, `timed_out`, `cancelled`)
- `depth`, `budget_tokens`, `budget_steps`, `tokens_used`, `steps_used`
- `deadline_at`, `created_by`, `created_at`, `finished_at`
- `approval_id` (nullable; required for write-capable dots)

**`dot_executions`:** add a nullable `task_id`. Existing rows stay valid.

### 3.2 Contracts

**`TaskSpec`:** `dot_name`, `prompt`, `inputs` (JSON), `budget` (tokens, steps, seconds), `failure_policy` (`fail` or `continue`), `writes_requested` (bool), and `approval_id` (optional).

**`ResultSpec`:** `task_id`, `status`, `output`, `error_code` (from `dot_errors.py`), `usage`, and `child_task_ids`.

Both are Pydantic models in `schemas.py`, so they also define the HTTP shape.

### 3.3 Delegation rules (defaults, to be decided)

- A dot creates child tasks only through the runtime, never by calling `run_dot` directly.
- Maximum depth is 3. Maximum children per task is 5.
- A child inherits the parent's remaining budget and cannot exceed it.
- A dot may delegate only to dots on its allowlist.

### 3.4 Permissions

- Each dot has an allowlist of tools and an allowlist of dots it may delegate to.
- Delegation never implies write permission. A write-capable child needs its own `approval_id`.

### 3.5 Cancellation and failure

- Cancellation is cooperative. A cancelled task stops before its next step. The existing 120-second `asyncio.wait_for` remains the hard limit per attempt.
- Cancelling a parent cancels all of its non-terminal children.
- `failure_policy=fail` propagates the child's error to the parent. `continue` records the error and lets the parent proceed.

### 3.6 Verification gate

- A root task becomes `completed` only if its registered verifier passes.
- A dot with no verifier is marked `unverified`, and it cannot be the root of a write.
- Verifiers are registered per dot. Generated project outputs use `build_verifier.py`.

### 3.7 Observability

- Telemetry rows carry `task_id`. Aggregates gain a per-root view.
- Cost and token usage roll up to the root task.

### 3.8 API surface (proposed)

- `POST /api/dots/dispatch` is unchanged. It creates a root task at depth 0.
- Add `GET /api/tasks/{id}`, `POST /api/tasks/{id}/cancel`, and `GET /api/tasks/{id}/tree`.

No change to the lead pipeline, existing dot names, or the approval flow.

## 4. Non-goals

- No job queue (Redis, Celery). Revisit only if concurrency demands it.
- No new dots.
- No autonomous scheduling.
- No write path that bypasses approval.
- No change to the lead pipeline.

## 5. Work breakdown

| Step | Deliverable | Gate or acceptance |
|---|---|---|
| 8A | Blockers resolved | G1–G8 |
| 8B.1 | Data model and migration; existing rows unchanged | Migration test on a copy of the database |
| 8B.2 | `TaskSpec` and `ResultSpec`; runtime for depth 0 | Single dispatch behaves as before; existing tests pass |
| 8B.3 | Delegation with depth, fan-out, and budget limits | Delegation tests in MULTI_AGENT_READINESS section 5 |
| 8B.4 | Cancellation and failure propagation | Cancellation and propagation tests in section 5 |
| 8B.5 | Verification gate | A root task fails when its verifier fails |
| 8B.6 | API, docs, and audit trail | ADR written; counts updated |

Estimate: 2–3 weeks part-time after 8A (rough).

## 6. Risks

- **SQLite under nested writes.** Many small writes per task tree can contend. Measure before adding a queue.
- **Budget accounting.** Token counts depend on provider responses, and some providers may not return usage. Those tasks need a step budget as the fallback.
- **Prompt injection through child outputs.** A child's output becomes its parent's input. Treat child output as untrusted data in the parent's prompt.
- **Cost growth.** Depth and fan-out multiply calls. The defaults above cap this, but budgets must be enforced, not only logged.
- **Sandbox writes from children.** Each write needs its own approval, which means more approval traffic. Define how the user approves a whole tree without approving each node blindly.

## 7. Decisions required

1. Phase 8 telemetry contract: option (a) or (b) in the audit, section 6.
2. Scope: delegation within one request, not autonomous agents (MULTI_AGENT_READINESS section 4).
3. Promotion: wire it, or keep it manual.
4. Approval model: a separate approver, or a documented single-operator exception.
5. Delegation defaults: depth 3, fan-out 5, budget inherited. Or other values.
6. Approval granularity: a tree approved once at the root, or each write node approved separately.

**Approval**
- [ ] Approved for 8A
- [ ] Approved for 8B
- [ ] Changes requested
