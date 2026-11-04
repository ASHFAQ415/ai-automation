# Multi-Agent Readiness

**Status:** Draft for human review.
**Date:** 2026-11-03
**Baseline:** HEAD `d41692a` plus the working-tree changes listed in POST_RELIABILITY_AUDIT.md.
**Verdict:** Not ready for multi-agent collaboration.

---

## 1. Summary

The runtime executes single dot runs safely. It does not coordinate agents. One call path lets a dot invoke another: `self_improving_hub.py:204` calls `run_dot`. Beyond a single dispatch, the runtime has no task identity, no parent or child links, no dependency scheduling for dot runs, no cancellation, and no verification of dot outputs. The test suite covers only single dispatch.

## 2. Capability assessment

| Capability | Status | Evidence | Gap |
|---|---|---|---|
| Inter-agent delegation | PARTIAL | `self_improving_hub.py:204` calls `run_dot`. | No delegation request type. Caller identity is not propagated. No depth or fan-out limit. The target dot is not verified. |
| Typed task and result contracts | PARTIAL | HTTP models in `schemas.py`. Six typed error codes in `dot_errors.py`. | No agent-level `TaskSpec` or `ResultSpec`. The `run_dot` return type is NOT VERIFIED. |
| Shared project context | NOT VERIFIED | `memory_service.py:13`, `react_agent.py:17`, `self_improving_hub.py:25`, and `verification_sandbox.py:52` and `:105` reference memory or context. The smoke test name, "isolated session memory," points to per-session state. | Define shared versus isolated scopes. Read `memory_service.py`. |
| Parent-child task tracking | NOT IMPLEMENTED | No parent or child identifiers in app code. The `DotExecution` columns in EXECUTION_PLAN Phase 3.1 have no parent field; confirm against `models.py`. `risk_assessor.py:46` matched `children` and needs a check. | A task table with `parent_id` and `root_id`. |
| Dependency-aware execution | PARTIAL | `graph/engine.py:218` imports `BlockDAG` from the deprecated `dag_engine`. How the canonical engine uses it is NOT VERIFIED. No dependency between dot runs was found in the documented chain. | A scheduler for dot-to-dot dependencies. |
| Agent permissions | PARTIAL | Per-dot `writes` flag. Approval gate for write dots. Hermes API key scoping, which is name-based and NOT VERIFIED. | No per-dot tool allowlist. No delegation allowlist. No RBAC. |
| Execution budgets and timeouts | PARTIAL | 120-second dispatch timeout and one retry, tested (`test_dot_retry.py`, 4 of 4 pass). | No token, step, or cost budget. No budget shared across a task tree. |
| Failure propagation | PARTIAL | Failures return typed errors and write telemetry rows. | Nothing propagates to a parent, because none exists. No cancellation path. |
| Final result verification | PARTIAL | `build_verifier.py` (13-point) covers generated projects, per the report. The call site is NOT VERIFIED. | Dot outputs have no verification step in the documented chain. |

## 3. Readiness gates

Each gate must pass before multi-agent work starts.

- **G1.** The full test suite is green, and the Phase 8 regression is resolved.
- **G2.** Auth is re-verified after key rotation, with unauthenticated GET tests added.
- **G3.** Sandbox promotion is wired with its own approval, or documented as a manual step.
- **G4.** The canonical orchestrator no longer imports the deprecated `dag_engine`.
- **G5.** `session_id` is validated before it is used in a filesystem path.
- **G6.** Approval creation is separated from approval use, or a single-operator exception is documented.
- **G7.** `TEST_MODE` branches fail closed outside tests.
- **G8.** CI blocks on security scans, or each exception is recorded with an owner.

## 4. Scope decision

"Multi-agent" covers two different things:

- **Delegation inside one request.** A dot calls a bounded set of other dots, all under one budget, one task tree, and one approval scope. This is feasible once gates G1–G8 pass and Phase 8B is built.
- **Autonomous agents.** Agents that start their own tasks, run on schedules, or act without a user-triggered request. This is not recommended for this codebase until the first option has run reliably for a while.

Recommend the first option. Decide this before Phase 8 design starts.

## 5. Tests that do not exist yet

These must exist before a capability is marked IMPLEMENTED.

- Delegation depth and fan-out limits are enforced.
- A child task cannot exceed its parent's budget.
- A write by a child without approval is denied.
- Cancelling a parent cancels its non-terminal children.
- A child failure reaches the parent with the correct error code.
- A root task fails when its verifier fails.
- A dot cannot delegate to a dot outside its allowlist.
