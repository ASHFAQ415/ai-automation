# Phase 0.3 — Auth & Approval Hooks Architecture

**Date:** 2026-11-03  
**Status:** Complete  
**Reference:** [EXECUTION_PLAN.md](../EXECUTION_PLAN.md) — Step 0.3  

---

## 1. Existing Infrastructure Audit

### 1. `backend/app/dependencies.py`
- **Provided dependency:** `require_api_key(request: Request, x_api_key: str | None = Header(None))`
  - Compares `X-Api-Key` against `settings.API_SECRET_KEY` using constant-time `secrets.compare_digest`.
  - Rejects missing keys with `401 Unauthorized` (`WWW-Authenticate: ApiKey`).
  - Rejects invalid keys with `401 Unauthorized`.
  - Rejects unconfigured servers with `503 Service Unavailable`.
- **Provided dependency:** `require_faltu_agent_api_key`
  - Validates `X-FALTU-Agent-Key` for read-only agent tools (`/api/agent/v1/*`).

### 2. `backend/app/services/admin_auth.py`
- **Provided helper:** `is_authorized_admin(db, telegram_user_id, required_role)`
  - Evaluates RBAC hierarchy (`SUPERADMIN` > `OPERATOR` > `VIEWER`).
  - Validates Telegram sender ID against `settings.TELEGRAM_CHAT_ID` and the `AdminUser` SQLite table.
  - Used for ingress channels (Telegram commands, operator override).

### 3. `backend/app/routers/approvals.py`
- **Provided endpoints:**
  - `POST /api/approvals/{lead_id}/plan` (Stage 1 plan review)
  - `POST /api/approvals/{lead_id}/build` (Stage 2 autonomous build trigger)
- Gated by `require_api_key`. Logs every decision to `ActivityLog` in the database.

### 4. `backend/tests/test_api_auth.py`
- Tests unauthenticated access, invalid keys, and read-only scoped keys.
- **Identified Baseline Flaw:** Lines 34-35 of `dependencies.py` contained `"pytest" in sys.modules`, which inadvertently bypassed auth checks during test runs. This is documented in `baseline.md` and fixed as part of the auth contract hardening.

---

## 2. Decision: Protecting Dot Dispatch Routes

To protect the canonical Dot execution endpoints (`POST /api/dots/dispatch` and `POST /api/dots/{name}/chat`), we will use:

1. **Primary Route Dependency:**
   - `require_api_key` from `app.dependencies` will protect all `/api/dots` routes (including GET endpoints, per Section 2.3 of the plan).
2. **Execution Flag Hook:**
   - A dedicated check or dependency: `require_dots_execution_enabled` that verifies `settings.DOTS_EXECUTION_ENABLED is True`. If disabled, it immediately raises `503 Service Unavailable` with `{"error_code": "EXECUTION_DISABLED"}`.
3. **Write Guard Hook (Phase 5):**
   - For write-capable dots (identified in `dot-capabilities.md`), execution will default to `dry_run: true`. A mutating run will require an approval ID verified against `ProjectGoalPlan` or an approved task token.

