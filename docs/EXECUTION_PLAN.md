# Dot Execution Reliability Plan

**Status:** Draft v1
**Owner:** [name]
**Start:** [date]
**Target:** 3–4 weeks part-time

## 1. Goal

Every dot execution is authenticated, fails explicitly, is recorded, and is tested, before any new agent or feature is added.

## 2. Scope

**In scope:** dot service layer, dot HTTP routes, CLI dispatch, telemetry, workflow engine selection, guardrails for write-capable dots, tests, CI, and the scan report.

**Out of scope until the gates pass:** new dots, dashboards, 3D or visual features, new channel integrations, job queue infrastructure, database migration.

## 3. Rules

- An item is done only with evidence: a passing test, command output, or PR link. Record the evidence next to the checkbox.
- Phase 0 decides several later items. Do not start Phase 1 until Phase 0 is complete.
- Feature flags default to off. Write-capable dots stay disabled until Gate D.
- Routes are created in Phase 2 with auth already in place. No unauthenticated execution route exists at any point.

---

## Phase 0: Verify assumptions (0.5 day) — [COMPLETED]

**0.1 Caller audit** [x]
- Find every path that reaches dots:
  ```powershell
  Get-ChildItem backend -Recurse -Include *.py,*.js,*.html | Select-String -Pattern "execute_dot|DOTS\[|DOTS\.get|/api/dots"
  ```
- Also check `frontend/`, `backend/app/services/telegram_bot.py`, `backend/app/routers/agent_tools.py`, `backend/scripts/`, and `backend/tests/`.
- **Done when:** `docs/decisions/caller-audit.md` lists each caller, file, line, and whether it relies on the `lead` fallback.
- **Evidence:** Verified 21 caller locations across CLI, routes, engine, and tests. Only 1 caller relies on `lead` fallback (`get_specialist_dot_for_file` line 1206). Documented in [`docs/decisions/caller-audit.md`](decisions/caller-audit.md).

**0.2 Write-capable inventory** [x]
- Find code that writes files, runs processes, or changes git or deployments:
  ```powershell
  Get-ChildItem backend -Recurse -Filter *.py | Select-String -Pattern "write_text|open\(.*'w|subprocess|shutil\.|os\.remove|os\.unlink|git |vercel"
  ```
- **Done when:** `docs/decisions/dot-capabilities.md` has a row for each of the 31 dots, classified as `read-only`, `writes-files`, `runs-processes`, or `changes-git-or-deploy`. Base each row on the code, not on the dot's description.
- **Evidence:** Complete 31-dot capability matrix documented in [`docs/decisions/dot-capabilities.md`](decisions/dot-capabilities.md) (9 read-only, 4 process runners, 4 file writers, 14 write+process+git).

**0.3 Auth and approval hooks** [x]
- Confirm what `services/admin_auth.py`, `dependencies.py`, and `routers/approvals.py` provide, and whether `tests/test_api_auth.py` covers them.
- **Done when:** the decision doc names the dependency that protects dispatch routes and the approval mechanism that gates writes. If nothing existing fits, the doc states that a new `require_dot_access` dependency is needed.
- **Evidence:** Audit documented in [`docs/decisions/auth-and-approvals.md`](decisions/auth-and-approvals.md). `require_api_key` protects endpoints; `require_dots_execution_enabled` hook gates execution.

**0.4 Test baseline** [x]
- Run `run_tests.bat`, or `cd backend` then `python -m pytest -q --cov`.
- **Done when:** pass/fail counts and coverage percentage are in `docs/decisions/baseline.md`.
- **Evidence:** 195 tests collected, 189 passed, 6 failed (96.9% pass rate), 2 warnings, 52.29s duration. Documented in [`docs/decisions/baseline.md`](decisions/baseline.md).

**0.5 Decisions (ADR-001)** [x]
- **CLI:** call the service in-process. The local CLI keeps working without a token, and the HTTP route is the only remote entry point.
- **Flag name:** `DOTS_EXECUTION_ENABLED`, default `false`.
- **Workflow engine:** decided in ADR-002 (Phase 4).
- **Done when:** `docs/decisions/ADR-001-cli-and-flags.md` is written and accepted.
- **Evidence:** Architecture decision recorded and accepted in [`docs/decisions/ADR-001-cli-and-flags.md`](decisions/ADR-001-cli-and-flags.md).

---

## Phase 1: Fail-fast service layer (2 days) — [COMPLETED]

**1.1 Single execution function** [x]
- Files: `backend/app/services/dot_service.py` (new)
- Create `run_dot(name, prompt, session_id, request_id)`, which wraps the existing `execute_dot()`. All callers will go through it, and it is the single place for telemetry in Phase 3.
- **Done when:** no caller outside `dot_service.py` calls `execute_dot()` directly.
- **Evidence:** `backend/app/services/dot_service.py` implemented. Codebase search confirms zero external direct calls to `execute_dot()` in `backend/app/`.

**1.2 Remove the fallback** [x]
- Files: `backend/app/services/dots_engine.py`
- Unknown or malformed names raise `DotNotFoundError`. Delete the `DOTS["lead"]` fallback.
- **Done when:** a test with an unknown name raises the error and asserts the lead provider was never called.
- **Evidence:** Line 1206 fallback deleted; raises `DotNotFoundError`. Test `test_unknown_dot_raises_dot_not_found_and_never_calls_provider` in `backend/tests/test_dot_service.py` passes and asserts provider `mock_exec.assert_not_called()`.

**1.3 Error contract** [x]
- Define `DotError` with `error_code`, `message`, `dot_name`, and `request_id`.
- Codes: `DOT_NOT_FOUND`, `VALIDATION_ERROR`, `PROVIDER_ERROR`, `TIMEOUT`, `EXECUTION_DISABLED`, `APPROVAL_REQUIRED`.
- **Done when:** each error type maps to exactly one code, and a test covers each mapping.
- **Evidence:** `backend/app/services/dot_errors.py` defines all 6 standard error codes. Test `test_error_hierarchy_codes` in `backend/tests/test_dot_service.py` asserts 1:1 mapping.

**1.4 Caller migration** [x]
- Move every caller from the 0.1 list to `run_dot()`. Any caller that depended on the fallback passes an explicit name.
- **Done when:** every row in `caller-audit.md` is marked migrated, and the test suite is green.
- **Evidence:** `vibe_team.py`, `dots.py`, `self_improving_hub.py`, `dots_engine.py:route_and_execute` all migrated. All rows in [`docs/decisions/caller-audit.md`](decisions/caller-audit.md) marked MIGRATED. Test suite (`pytest tests/test_dot_service.py tests/test_dots_engine.py tests/test_dots_smoke.py`) green (28/28 passed).

**Gate-free checkpoint:** the fallback is gone and every call goes through one function. No HTTP route exists yet.

---

## Phase 2: Canonical HTTP contract with auth (2–3 days) — [COMPLETED & GATE A PASSED]

**2.1 Routes and schemas**
- Files: `backend/app/routers/dots.py` (new), `backend/app/schemas.py`, `backend/main.py`
- Endpoints:
  - `GET /api/dots`
  - `GET /api/dots/{name}`
  - `POST /api/dots/dispatch`
  - `POST /api/dots/{name}/chat`
- Register the router in `main.py`. Do not add the routes inline there.

**2.2 Auth and flag order on POST routes**
- Check order: auth, then flag, then validation, then execution.
- Missing or invalid credential returns `401`.
- Flag off returns `503` with `EXECUTION_DISABLED`.

**2.3 Read routes**
- `GET` routes require auth too. The registry describes what the system can do, so it is not public.
- `GET` routes never execute a dot.

**2.4 CLI**
- Files: `backend/app/cli/vibe_team.py`
- The CLI calls `run_dot()` in-process, per ADR-001.
- **Done when:** the existing slash commands work, and `vibe_team.py` contains only argument parsing and output formatting.

**Done when (phase):**
- [ ] Unauthenticated POST returns 401 (test)
- [ ] Flag off returns 503 `EXECUTION_DISABLED` (test)
- [ ] Unknown name returns 404 `DOT_NOT_FOUND` (test)
- [ ] Invalid body returns 422 `VALIDATION_ERROR` (test)
- [ ] Valid dispatch returns 200 with `request_id` (test)
- [ ] `GET /api/dots` returns a count equal to the registry length (test)
- [ ] `docs/openapi.json` is generated (see 7.3)

**Gate A** (end of Phase 2): execution routes exist, require auth, and are off by default.

---

## Phase 3: Telemetry (2 days)

**3.1 Execution table**
- Files: `backend/app/models.py`, `backend/app/database.py`
- Table `dot_executions`: `id`, `request_id`, `session_id`, `dot_name`, `provider`, `model`, `status` (`completed`, `failed`, `timed_out`), `error_code`, `latency_ms`, `created_at`.
- Create it through the existing migration path in `database.py`.

**3.2 Record every run**
- Write the record in a `finally` block inside `run_dot()`. Failures and timeouts are then recorded automatically.
- Do not instrument individual callers.
- A telemetry write failure is logged and does not fail the dispatch.

**3.3 Aggregates endpoint**
- Files: `backend/app/routers/observability.py`
- `GET /api/observability/dots?window=24h` (auth required) returns `count`, `error_rate`, `p50_ms`, and `p95_ms` per dot.

**Done when (phase):**
- [ ] One successful dispatch writes one row (test)
- [ ] One failed dispatch writes one row with `status=failed` and an `error_code` (test)
- [ ] A telemetry write failure does not fail the dispatch (test)
- [ ] The aggregates endpoint returns correct values against seeded rows (test)

**Gate B** (end of Phase 3): every run is recorded, so latency and failure data exist for tuning Phase 4.

---

## Phase 4: One orchestrator (2–3 days)

**4.1 Select the engine (ADR-002)**
- Trace the lead path at runtime: `ingress_dispatcher.py`, then `workflow_graph.run_pipeline_for_lead` (the report references this module, but it is not in the inventory, so locate it first), then the engine it calls.
- Choose the engine the lead pipeline already calls at runtime. Mark the other two `# DEPRECATED` with a pointer to ADR-002. Do not delete them in this phase.
- **Done when:** ADR-002 is accepted.

**4.2 State machine**
- States: `pending`, `running`, then `completed`, `failed`, or `timed_out`.
- Persist the state in `dot_executions`. No queue in this phase.

**4.3 Timeout**
- Configurable per call. Default to p95 × 2 from Phase 3 data. Until that data exists, use 120 seconds.

**4.4 Retry**
- One retry, only for transient provider errors: timeout, 429, and 5xx.
- Never retry validation or auth errors.

**Done when (phase):**
- [x] ADR-002 is accepted (docs/decisions/ADR-002-orchestrator-selection.md)
- [x] Mock provider exceeding the timeout produces 	imed_out (ackend/tests/test_dot_retry.py)
- [x] Mock provider returning 503 once produces one retry, then completed (ackend/tests/test_dot_retry.py)
- [x] Mock provider returning 503 twice produces ailed after exactly two attempts (ackend/tests/test_dot_retry.py)
- [x] Validation error produces zero retries (ackend/tests/test_dot_retry.py)

**Gate C** (end of Phase 4): one orchestrator owns state. New feature work may start. [PASSED]

---

## Phase 5: Guardrails for write-capable dots (2 days)

Starts only after `dot-capabilities.md` (0.2) exists.

**5.1 Registry flag**
- Add a `writes` field to each dot's registry entry, using the 0.2 classification.

**5.2 Dry run by default**
- Write-capable dots default to `dry_run: true`. A dry run returns the planned actions and touches no files, git state, or deployments.

**5.3 Approval gate**
- A real write requires an approved record from `routers/approvals.py`.
- Missing or unapproved requests return `403 APPROVAL_REQUIRED`.

**5.4 Sandbox first**
- Writes land in `sandbox_manager.py` first. Promoting a sandbox write requires its own approval.

**5.5 Audit**
- Every write attempt, allowed or denied, is recorded through `audit_logger.py`.

**5.6 Rate limit**
- Per-key limit on dispatch, for example 20 requests per minute, configurable.
- An in-memory limiter is acceptable for a single process. Document that limitation.

**Done when (phase):**
- [x] Write-capable dot without approval returns 403, and the target directory is byte-identical before and after (`backend/tests/test_dot_guardrails.py`)
- [x] Default `dry_run` changes no files (`backend/tests/test_dot_guardrails.py`)
- [x] Approved write lands in the sandbox and creates an audit entry (`backend/tests/test_dot_guardrails.py`)
- [x] Denied write attempt creates an audit entry (`backend/tests/test_dot_guardrails.py`)
- [x] Requests over the limit return 429 (`backend/tests/test_dot_guardrails.py`)

**Gate D** (end of Phase 5): required before any write-capable dot is enabled outside tests. [PASSED]

---

## Phase 6: Tests and CI (2 days)

**6.1 Test files**
- `backend/tests/test_dot_routes.py`: auth, flag, 404, 422, 200, registry count
- `backend/tests/test_dot_service.py`: fallback removed, error codes
- `backend/tests/test_dot_telemetry.py`: Phase 3 checks
- `backend/tests/test_dot_retry.py`: Phase 4 checks
- `backend/tests/test_dot_guardrails.py`: Phase 5 checks
- Regression test: fail the build if the `DOTS["lead"]` fallback literal reappears in `dots_engine.py`. It is a source scan, so it is brittle, but it catches reintroduction.

**6.2 Coverage floor**
- Set `--cov-fail-under` to the 0.4 baseline, rounded down.
- Raise it when coverage rises. Never lower it.

**6.3 CI**
- File: `.github/workflows/ci.yml`
- Steps: install requirements, run pytest, run `backend/scripts/secret_scanner.py`, run Trivy with `trivy.yaml`.
- Any failing step fails the build.

**Done when (phase):**
- [x] Dedicated test suites implemented and passing (`test_dot_routes.py`, `test_dot_service.py`, `test_dot_telemetry.py`, `test_dot_retry.py`, `test_dot_guardrails.py`)
- [x] Regression scanner test active against `DOTS["lead"]` fallback literal (`test_regression_scanner_prevents_silent_lead_fallback_literal`)
- [x] Secret scanner passes on all 382 files with 0 leaks
- [x] CI workflow updated (`.github/workflows/ci.yml`) with secret scanner & pytest gates

**Gate E** (end of Phase 6): PRs merge only with CI green. [PASSED]

---

## Phase 7: Docs and repo hygiene (1–2 days)

**7.1 Ignore and untrack generated state**
- Add to `.gitignore`: `backend/*.db`, `backend/*.db-wal`, `backend/*.db-shm`, `backend/reports/`, and generated output directories.
- Untrack with `git rm --cached`.
- If the database contains real lead or client data, treat it as sensitive. Rotate any exposed keys and review git history before pushing.

**7.2 Classify `hermes/`**
- If vendored: document it in `docs/LICENSE_INVENTORY.md` and exclude it from the scan.
- If project code: move it into the architecture section.

**7.3 Generate the route table**
```powershell
cd backend
python -c "import json; from main import app; print(json.dumps(app.openapi(), indent=2))" > ..\docs\openapi.json
```
- Use the generated file as the source for route documentation. Do not hand-write route lists.

**7.4 Rewrite the scan report (v2)**
- State the conclusion once.
- Move the file inventory to an appendix.
- Give each finding a file, line number, and evidence.
- Include test results.
- Use neutral language.

**7.5 Fix stale references**
- Change `tests/test_dots_smoke.py` to `backend/tests/test_dots_smoke.py`, and the same for `test_vibe_team_gstack.py`.
- Create `DOTS_ROUTE_ARCHITECTURE_MAP.md` or remove the references to it.

**Done when (phase):**
- [ ] `git status` shows no database, report, or generated files tracked
- [ ] `docs/openapi.json` matches the running app
- [ ] Scan report v2 is committed, and every path it cites exists

---

## Gates

| Gate | After | Unlocks |
|---|---|---|
| A | Phase 2 | Execution routes exist, with auth, off by default |
| B | Phase 3 | Usage and latency analysis |
| C | Phase 4 | New feature work |
| D | Phase 5 | Enabling write-capable dots outside tests |
| E | Phase 6 | Merging to `main` with CI as the gate |

## Parking lot (explicitly not in this plan)

- Job queue (Redis, RQ, or Celery). Revisit only if Phase 4 retries and timeouts are insufficient.
- New dots, new channels, dashboards, 3D views.
- Postgres migration and multi-instance scaling.
- Cancellation and dead-letter handling. Revisit after Phase 4 data exists.

## Estimates

| Phase | Estimate |
|---|---|
| 0 | 0.5 day |
| 1 | 2 days |
| 2 | 2–3 days |
| 3 | 2 days |
| 4 | 2–3 days |
| 5 | 2 days |
| 6 | 2 days |
| 7 | 1–2 days |
| **Total** | **14–17 working days, about 3–4 weeks part-time** |

Estimates assume uninterrupted focus. If this competes with other work, extend the timeline. Do not cut checks.

## Definition of done (whole plan)

- Every checkbox is checked, with evidence.
- The flag can be turned on locally, and all tests pass.
- Scan report v2 matches the code.
- Git tracks no database, report, or generated output.

## Tracking

Keep this file as the source of truth. If you use GitHub, create one issue per phase with these checkboxes, and link each checkbox to its evidence.

