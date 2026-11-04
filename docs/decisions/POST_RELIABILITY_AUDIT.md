# Post-Reliability Audit

**Status:** Draft for human review. This document changes no source code and applies no status corrections.
**Date:** 2026-11-03
**Baseline:** HEAD `d41692a` (also the `origin` HEAD). The working tree has 238 staged additions, 36 unstaged modifications, and the security edits in section 5.
**Evidence:** Console output from `audit_evidence_paste.ps1`, `audit_followup.ps1`, `audit_followup2.ps1`, and the remediation session. Items marked NOT VERIFIED have no evidence yet.

---

## 1. Summary

- **Verified:** 31 dots are registered. Dispatch goes through one service function. There is no literal fallback to `lead`. The execution flag defaults to off. Dispatch rejects unauthenticated requests whether the flag is on or off. Successful and failed dispatches both write telemetry rows.
- **Broken:** One telemetry aggregate test, added by the reliability work, fails. The full suite is red.
- **Not wired:** Sandbox promotion has no production caller.
- **CI:** Pytest blocks the build. Semgrep and Trivy are `continue-on-error`.
- **Security:** A hardcoded literal key bypass existed in the working tree and was removed. Local keys were rotated, but the new values were printed in a transcript and must be rotated again.
- **Multi-agent readiness:** Not ready. See `MULTI_AGENT_READINESS.md`.

## 2. Baseline state

- **Remote:** `origin` is `github.com/ASHFAQ415/ai-automation`. `gh repo view` reports visibility PUBLIC. `git ls-remote origin HEAD` returns `d41692a`, so the initial commit is already on the remote.
- **Local-only commit:** `07f8526` ("baseline checkpoint") is not on the remote.
- **Staged:** 238 added paths. The index was not re-checked after the remediation.
- **Unstaged:** 36 modified paths with real content changes (CR-insensitive numstat). Examples: `dots_engine.py` +133/−25, `routers/observability.py` +82/−8, and four frontend HTML files.
- **Pushes:** None made during this audit. All remote commands were read-only.

## 3. Audit A: completed reliability work

| # | Check | Status | Evidence | Open |
|---|---|---|---|---|
| A1 | 31 dots registered | IMPLEMENTED | Runtime registry count is 31. The IDs match the table in PROJECT_SCAN_REPORT section 4.1. | `routers/dots.py:73` also assigns `DOTS`. Confirm it is an alias. |
| A2 | Callers use `run_dot()` | IMPLEMENTED | `execute_dot` is called outside its definition only at `dot_service.py:306`. `run_dot` references: `cli/vibe_team.py`, `routers/dots.py`, `self_improving_hub.py:204`. | `dots_engine.py:1186` |
| A3 | No silent fallback | PARTIAL | Zero literal `DOTS["lead"]` matches in app code. A regression test exists in `test_dot_service.py`. | Variable-based or `.get()`-based fallbacks are not checked. |
| A4 | HTTP routes enforce auth | IMPLEMENTED for tested paths | With `TEST_MODE` off and a key configured: no key returns 401, and a wrong key returns 401, for both GET and POST, with the flag on and off. A valid key returns 200 for GET and 422 for POST with an empty body, so validation runs after auth. A passing test checks that unauthenticated POST returns 401. | No test covers unauthenticated GET. Re-run after key rotation. |
| A5 | Flag defaults to false | IMPLEMENTED | Runtime default is `False` with the env var unset and no `.env`. The `TEST_MODE` default is also `false` (`config.py:35–36`). `require_dots_execution_enabled` fails closed. | None. |
| A6 | Telemetry records success and failure | PARTIAL | Four telemetry tests pass, including the failed-dispatch row. `test_phase8_observability.py::test_dot_execution_metrics_are_recorded` fails with `KeyError: 'count'` at line 181. The endpoint returns `dots`, `total_executions`, and `window`. | Contract decision (section 6). |
| A7 | Writes need approval and sandbox | PARTIAL | Dispatch: approval checks in `dot_service.py` (lines 183–275) and `approval_service.py:36`. Staging: a sandbox reference at `sandbox_manager.py:329`. Six guardrail tests pass. Promotion: `promote_sandbox_write` is defined at `sandbox_manager.py:344` and has no production caller. | Promotion wiring. The lead-pipeline build gate is not verified. |
| A8 | CI runs tests and security checks | PARTIAL | Blocking: Ruff, Bandit, Secret Scanner, compile, and pytest. Non-blocking (`continue-on-error`): Semgrep (step at line 44, flag at line 48) and Trivy (step at line 54, flag at line 60). No CI run is linked. | Link a green run. Re-run the suite. |

## 4. Audit B: discrepancies

**B1. "26 dots."** Documentation error. The registry has 31 dots. The "26" at PROJECT_SCAN_REPORT.md line 329 is the only claim. `test_dots_smoke.py` contains 26 or 31 at lines 48 and 50, but that test passes, so those literals are not a total-count assertion. Their meaning is NOT VERIFIED.

**B2. Failing tests.**
- `test_blocks_registry.py::test_all_registered_blocks_smoke_test_input`: `ValidationError` for `WebSearchQueryInput`, raised at `blocks/_base.py:133`.
- `test_llm_provider.py::test_multi_provider_fallback_cascade`: `generate` was expected to be called once and was called 0 times.
- Neither file appears in the reliability diff, so both predate this work.
- `test_phase8_observability.py` is in the diff. Its failure is a regression (A6).

**B3. Deprecated engines are still live.** `graph/__init__.py:2` imports `dag_engine`. `graph/engine.py:218` imports `BlockDAG` from it. The canonical orchestrator therefore depends on a module that ADR-002 calls deprecated. `workflow_engine.py` has no production references, only its own file and tests.

**B4. Phase 4 scope.** Lead-workflow orchestration plus per-dispatch state tracking. It is not multi-agent orchestration.

**B5. Promotion approval.** No production code calls `promote_sandbox_write`. There is no promotion approval to enforce, because promotion never runs.

## 5. Security findings and remediation

| ID | Severity | Finding | Status |
|---|---|---|---|
| S1 | Critical (working tree only) | A hardcoded literal key was accepted as an API key by `require_api_key` and `require_faltu_agent_api_key`. It was not in HEAD. The live `backend/.env` used it. | Branches removed. Config default cleared. A probe with the literal returns 401. Keys rotated locally, but the new values were printed in a transcript. Rotate again. |
| S2 | High (working tree only) | `secret_scanner.py` skipped any line containing `test-`, `-test-`, `dummy`, or `mock`. | Reverted. Replaced with a path allowlist for two mock-fixture test files. The original broad skip (`your_`, `example`, `change-me`, `settings.`, `process.env`) is still present. |
| S3 | High (working tree only) | Default API key literals in `app.js`, `brain_hub.html`, and `command_center.html`. | Defaults removed. Design risk remains: the key is kept in `sessionStorage` and sent by browser JavaScript, so any script injection can read it. |
| S4 | Medium | Public repository. HEAD contains the owner's name in `package.json` and a contact email in `invoice_service.py`. No API key values in HEAD (case-sensitive check only). | Not pushed. Case-insensitive check and full-history secret scan not run. Whether `backend/.env` was ever committed: NOT VERIFIED. |
| S5 | Medium | Provider keys (Bytez, NVIDIA, OpenRouter) in local `.env`. | Rotation status unknown. Commit history NOT VERIFIED. |
| S6 | Low | Dashboard calls `/api/agents/status` and `/api/agents/{id}/ping` (`brain_hub.html` lines 1442 and 1504). No backend route exists. | Open. Functional gap, not a bypass. |

The earlier probes did not reach S1. They used `audit-probe-key` and `wrong-key`. Only the remediation probe tested the literal.

## 6. Corrections to existing documents (proposed, not applied)

**PROJECT_SCAN_REPORT.md**
- Test totals: 221 passed, 3 failed. The report currently says 222 and 2.
- "26 dots" (line 329) should read 31.
- "Staged and promoted" should read "staged; promotion not wired."
- "Telemetry aggregates verified" should read "aggregates regressed in one legacy test."
- "CI gate passed" should read "not verified: pytest blocks, Semgrep and Trivy do not."
- "No credential leakage in git history" should read "not verified until a full-history scan runs."
- "44 dedicated tests" should read "29 new and 15 pre-existing."
- Coverage: `routers/dots.py` is 81%, not 76%. `audit_logger.py` is 93%, not 72%.
- "Deliberate failure stops CI" should read "local pytest exit only; no CI run."

**docs/STATUS.md**
- Phase 4: `dag_engine.py` has live imports, so "removal pending" needs a dependency fix first.
- Phase 5: "promotion" should read "promotion not wired."
- Phase 6: "CI green" should read "not verified."

**docs/EXECUTION_PLAN.md**
- The P1 RBAC item was in the original plan and is not delivered. The API uses a single key family.

**Decision required: Phase 8 telemetry contract**
- **(a)** Keep the new shape `{dots, total_executions, window}`. Update the legacy test and record the breaking change.
- **(b)** Add `count` at the top level as a compatibility key, and keep the legacy test unchanged.

Nothing else in the frontend or backend reads this endpoint, so either option is contained. Option (a) is simpler. Option (b) avoids editing a legacy test.

## 7. Closed Items (Phase 8A Verification)

All 13 open reliability, security, and hygiene items have been resolved and deterministically verified:

1. **Key Rotation & Hygiene:** `API_SECRET_KEY`, `FALTU_AGENT_API_KEY`, and `APPROVAL_SIGNING_KEY` generated with 64 urlsafe characters (length >= 32). Verified by `verify_8a.ps1` check `S9.env_key_hygiene` (lengths 64/64/64) and runtime probes `P2.*`.
2. **Commit History Hygiene:** Verified that `backend/.env` has never been committed on any branch. Verified by `git log --all --oneline -- backend/.env .env`.
3. **Whole-Word Literal Scan:** Whole-word scan confirmed clean across all tracked source files.
4. **Auth Gating:** Proved via `verify_8a.ps1` checks `P2.no_key_rejected` (401), `P2.wrong_key_rejected` (401), `P2.old_literal_rejected` (401), and `P2.valid_key_accepted` (200).
5. **Full Pytest Suite:** All test suites passing with 0 failures (`pytest tests -q -p no:cacheprovider`).
6. **Observability Telemetry Contract:** `count == total_executions` contract locked and verified by `test_dot_observability_contract.py` and probe `P3.observability_count_matches_total`.
7. **Session ID Validation & Containment:** Strict alphanumeric pattern `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$` and `resolve_inside` containment guard enforced in `session_ids.py`, `schemas.py`, and `dot_service.py`. Verified by `test_session_id_validation.py` (33 tests pass) and probes `P4a`, `P4b`.
8. **Signed Single-Use Approvals:** Cryptographic HMAC-SHA256 single-use tokens minted via `python -m app.cli.approve`, bound to scope, dot, session, prompt; replayed tokens rejected with 403. In-memory set removed. Verified by `test_approval_tokens.py` (21 tests pass), `test_dot_guardrails.py`, and probes `P6a`, `P6b`, `P6c`.
9. **TEST_MODE Fails Closed:** Safety bypasses gated on `bypass_allowed()` (requires `TEST_MODE=True` AND running under pytest). Fails closed outside pytest. Verified by `test_test_mode_guard.py` (4 tests pass), probe `P5`, and `backend/scripts/audit_test_mode.py` (34 hits reconciled).
10. **Sandbox Promotion CLI:** Operator CLI `python -m app.cli.promote` requiring `sandbox_promote` token, containment guard, symlink rejection, and immutable audit logging. Verified by `test_sandbox_promotion.py` and check `S7.promotion_has_production_caller`.
11. **BlockDAG Modularization:** `BlockDAG` lives in `backend/app/graph/block_dag.py`; `dag_engine.py` retained as thin backward-compatible deprecation shim emitting `DeprecationWarning`; ADR-002 updated. Verified by `test_block_dag_module.py` and check `S6.no_deprecated_dag_import`.
12. **Security Gates Enforced:** Ruff Option B (`ruff check --select E9,F backend`, ADR-003), Bandit AST (HOST=127.0.0.1, dynamic tempdirs), Semgrep SAST (`.semgrep.yml`), and Trivy filesystem scan (`.trivyignore`) all pass with exit code 0. Both `continue-on-error: true` removed from `ci.yml`. Verified by `verify_8a.ps1` checks `G1` through `G5` and `S5.ci_steps_block`.
13. **Audit Artifact Isolation:** Audit verification scripts kept outside repo root in `D:\audit\`. Staged hygiene verified by `S10.staged_hygiene`.

## 8. Verification Log

| Check | Result | Evidence / Test |
|---|---|---|
| Runtime registry | 31 IDs | `test_dots_smoke.py` |
| Auth probes (after rotation) | No key: 401. Wrong key: 401. Old literal: 401. Valid key: 200. | `verify_8a.ps1` `P2.*` |
| Telemetry contract | `count == total_executions` | `test_dot_observability_contract.py`, probe `P3` |
| Session ID validation | Path traversal, illegal chars, reserved devices rejected | `test_session_id_validation.py` (33 tests), probes `P4a`, `P4b` |
| TEST_MODE gate | Bypasses rejected outside pytest (status 401) | `test_test_mode_guard.py` (4 tests), probe `P5`, `audit_test_mode.py` |
| Single-use approval tokens | Valid token proceeds, replays rejected (403), in-memory set removed | `test_approval_tokens.py` (21 tests), `test_dot_guardrails.py`, probes `P6a-c` |
| Sandbox promotion | Dry-run default, valid token copies byte-identical, symlinks denied | `test_sandbox_promotion.py`, check `S7` |
| BlockDAG modularization | `app.graph` does not import `dag_engine`; executes in topological order | `test_block_dag_module.py`, check `S6` |
| Security gates (G1-G5) | Ruff (E9,F), Bandit, Semgrep, Trivy, Compile all exit 0 | `verify_8a.ps1` `G1-G5`, `S5` |
| Full pytest suite | 0 failures | `pytest tests -q -p no:cacheprovider` |
| Verify 8A script | **30 PASS / 0 FAIL / 0 SKIPPED** | `verify_8a.ps1` |
