# ADR-006 — Chibi Autonomous Companion, Approval Gate & PID-Only Invariant

- **Status:** Accepted (Phase 0 Foundations)
- **Date:** 2026-12-17
- **Context:** Extending Chibi into an opt-in screen-aware companion with background job execution requires solving two architectural boundaries without weakening existing safety guarantees:
  1. **Human Approval Gate (`approval_gate.py`):** Multi-step plans proposed by the planner must be approved once by a real UI click on the Chibi Plan Card, while every step still receives its own single-use HMAC-SHA256 token bound to its canonical step digest. Agent runtime modules (`controller.py`, `policy.py`, `executor.py`, `planner.py`) must never import `approval_gate.py` or `issue_approval_token()`.
  2. **PID-Only Invariant (B3):** Existing user windows (e.g., personal Chrome, Notepad, VS Code) remain **read-only perception** targets. Mutating GUI/browser automation may only operate on processes, profiles, and workspaces spawned or owned by the agent.
  3. **Audit Tamper Resistance (B5):** `HashChainedAudit` supports HMAC-keyed chaining and an external head-hash anchor file (`anchor_path`) outside `state.sqlite` to detect full-chain SQLite rewrites.
- **Consequences:**
  - Every new capability ships behind a default-OFF `FeatureFlags` switch (`computer_use/flags.py`) and is enabled only after passing its phase gate.
  - Background jobs persist state in `jobs` and `job_steps`; crashed `RUNNING` jobs recover to `INTERRUPTED` and never auto-resume mutating steps.
