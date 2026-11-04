# ADR-001: CLI In-Process Execution & Feature Flag Architecture

**Date:** 2026-11-03  
**Status:** Accepted  
**Deciders:** Mohd Ashfaq, Antigravity Architecture Team  
**Consulted:** [EXECUTION_PLAN.md](../EXECUTION_PLAN.md) — Step 0.5  

---

## 1. Context & Problem Statement

The platform features two primary consumption modalities:
1. **Local Developer CLI (`vibe_team.py` / `vibe_team.bat`)**: Used by the operator directly on the workstation to run slash commands and interactive vibes without requiring server startup or HTTP overhead.
2. **Remote API / Control Plane**: Used by web dashboards, telegram bots, and webhook integrations over HTTP.

Previously, there was no uniform service layer separating execution logic from entry points, and no global safety switch existed to disable remote dot execution while under maintenance or security review.

---

## 2. Decision Drivers

- The local CLI must remain zero-friction for local developer operations (no mandatory API token or running HTTP server required).
- Remote HTTP endpoints (`POST /api/dots/dispatch`) must be strictly authenticated and default to disabled until verified.
- Telemetry, logging, error contracts, and guardrails must be consistent regardless of whether an execution was triggered via CLI or HTTP.
- Workflow engine consolidation is deferred to Phase 4 (ADR-002).

---

## 3. Considered Options

1. **Option 1: HTTP-Only Dispatch**
   - *Architecture:* The CLI calls `http://localhost:8000/api/dots/dispatch` using an admin bearer token.
   - *Tradeoffs:* Requires the backend server to be continuously running; breaks offline developer workflows; creates network serialization overhead for local operations.
2. **Option 2: Direct In-Process Service Call for CLI, HTTP Route for Remote (Selected)**
   - *Architecture:* Both the CLI and the HTTP route call a shared service function: `run_dot(name, prompt, session_id, request_id)` in `backend/app/services/dot_service.py`.
   - *Tradeoffs:* Allows CLI to work immediately in-process without requiring network connectivity or API tokens, while HTTP routes enforce authentication and feature flags before reaching the same service layer.

---

## 4. Decision Outcome

### A. CLI Architecture
- The CLI (`vibe_team.py`) will import and call `run_dot()` **in-process**.
- It will not require an API token when executed directly from the terminal.
- It will generate a local `session_id="cli:<uuid>"` and pass it into `run_dot()`.

### B. Feature Flag Configuration
- Configuration setting name: **`DOTS_EXECUTION_ENABLED`**
- Defined in: `backend/app/config.py`
- Default value: **`False`** (safe default)
- Environment variable: `DOTS_EXECUTION_ENABLED=false`
- Behavior on remote HTTP routes:
  - If `DOTS_EXECUTION_ENABLED is False`: Any `POST` to `/api/dots/dispatch` or `/api/dots/{name}/chat` immediately returns `503 Service Unavailable` with `{"error_code": "EXECUTION_DISABLED", "message": "Dot execution is disabled by server configuration."}`.
  - The local CLI running in-process is exempt from `DOTS_EXECUTION_ENABLED` unless explicitly configured otherwise.

### C. Workflow Engine Selection
- Deferred to Phase 4 (**ADR-002**), following runtime tracing of the lead-to-cash pipeline.

---

## 5. Consequences

### Positive
- Zero disruption to local CLI workflows (`vibe_team.bat`).
- Complete centralization of dot execution telemetry and error handling in `dot_service.py`.
- Safe default posture for remote exposure (Gate A).

### Negative / Risks
- Changes to `run_dot()` must ensure thread/async safety for both synchronous CLI wrappers and async FastAPI event loops.

