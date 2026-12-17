# Shared Cross-Zone Contracts (`contracts/`)

This folder defines the canonical, zone-agnostic contracts shared across `backend/`, `desktop_dongle/`, `computer_use/`, and `GATE_2027/`:

- **Error Codes (`contracts/events.py`):** `DOT_NOT_FOUND`, `VALIDATION_ERROR`, `PROVIDER_ERROR`, `TIMEOUT`, `EXECUTION_DISABLED`, `APPROVAL_REQUIRED`, `POLICY_DENIED`, `STOP_REQUESTED`, `VERIFICATION_FAILED`.
- **Write Policy:** Mutating actions default to `dry_run=True` and require explicit policy validation + approval token when `dry_run=False`.
- **Event Names:** Standard audit & telemetry event types (`WRITE_ALLOWED`, `WRITE_DENIED`, `WRITE_DRY_RUN`, `CU_ACTION_PROPOSED`, `CU_ACTION_VERIFIED`, `CU_STOP_TRIGGERED`).
