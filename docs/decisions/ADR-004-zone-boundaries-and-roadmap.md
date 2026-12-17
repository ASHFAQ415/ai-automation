# Architecture Decision Record 004: Product Zone Boundaries, `computer_use/` & Dev Logs

- **Status:** Accepted (2026-12-17)
- **Owner:** Mohd Ashfaq

## Context
The repository grew into four distinct products sharing one root (`backend/`, `desktop_dongle/`, `GATE_2027/`, `LUFFY_*`) alongside a new requirement for a Skydive-style `computer_use/` capability.

## Decision
1. **Separate by product, share by contract:**
   - Four active zones (`backend/`, `desktop_dongle/`, `GATE_2027/`, `LUFFY_FINAL/`) + fifth zone (`computer_use/`).
   - Shared event names, error codes, and approval rules live in `contracts/`.
   - `GATE_2027/` and `LUFFY_*` are treated as data/assets and excluded from backend import paths and CI lint scope.
2. **Seven Architecture Principles for `computer_use/` & Core:**
   - One spine, many surfaces (`FastAPI` -> `run_dot()` -> safety gates).
   - Model proposes, deterministic code disposes (`dry_run=True` default + allowlists + approval tokens).
   - Five separated concerns in `computer_use/`: `perception`, `planning/controller`, `policy`, `executor`, `verifier`.
   - External SQLite state (`state.sqlite` / `ProjectGoalPlan`), not chat context.
   - Five Dot families for future consolidation (Sales/Ops, Build/Dev, Quality/Security, Content/Media, Career/Exam).
   - Graceful degradation across LLM cascade with model attribution.
   - Hard `StopSignal` checked before every loop step/action.
3. **Separate Development Logs (`logs/dev/`)** from GATE study logs (`GATE_2027/DAILY_STUDY_LOG/`).

## Consequences
- `computer_use/` can be tested, evaluated, and hard-stopped in isolation without risking `backend/` or `GATE_2027/`.
- Git LFS (`.gitattributes`) prevents large `.glb`/`.blend` assets from bloating git history.
