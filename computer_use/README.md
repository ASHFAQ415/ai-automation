# Computer Use Zone (`computer_use/`)

Skydive-style computer-use subsystem separated into testable concerns:
1. `models.py` — Pinned Pydantic v2 `BaseModel` schemas (`extra="forbid"`).
2. `perception.py` — Read-only screen/window/workspace state capture (`observe()`), structural `<untrusted_screen_observation>` wrapping, and defense-in-depth sanitization.
3. `auth.py` — Single-use HMAC-SHA256 tokens bound to canonical action digest (`issue_approval_token` restricted to human channel; secret stored outside repo at `~/.gemini/secrets/cu_approval.key`, separate from backend `approval_tokens.py`).
4. `controller.py` — Planning loop & external SQLite task state (`GoalState` + `cu_audit` hash chain in `state.sqlite`).
5. `policy.py` — Deterministic validation (`StopSignal`, fail-closed `require_hotkey`, app allowlist excluding `terminal`/`vscode`/`browser`, canonical path scope, injection guard, `dry_run` config, consume-last token check).
6. `executor.py` — Executes policy-approved actions (spawns own `notepad.exe` PID only; `SendMessageTimeoutW` + `StopSignal` polling).
7. `verifier.py` — Post-action verification; only independent verification marks a step successful.

- **Hard Stop Path (`stop_signal.py`):** Checked before every action and inside wait loops; `require_hotkey=True` fails closed on mutating actions if `RegisterHotKey` fails.
- **Audit Chain Note:** `cu_audit` uses a `BEGIN IMMEDIATE` SHA-256 hash chain (`contracts/audit_chain.py`). Anyone with direct write access to `state.sqlite` could recompute the chain; HMAC-keyed chaining / external head-hash anchoring is a planned hardening step.
- **Negative Controls & Security Tests (`test_computer_use.py`):**
  - `test_issue_approval_token_not_imported_by_runtime_modules`
  - `test_hard_stop_signal_and_stale_file_behavior` & `test_hotkey_registration_failure_fails_closed`
  - `test_allowlist_refuses_terminal_vscode_and_browser`
  - `test_path_scope_rejects_outside_root_ads_and_unc`
  - `test_consume_token_last_out_of_scope_leaves_nonce_unused`
  - `test_hmac_token_binding_replay_expiry_and_dry_run_config`
  - `test_retry_never_retries_mutating_steps`
  - `test_hash_chained_audit_detects_tampering`
  - `test_negative_controls_wrong_readback_and_vanished_notepad`
  - `test_structural_observation_wrapper_and_sanitization`
  - `test_stop_timing_10_of_10_halts_under_1s`
  - `@pytest.mark.gui`: `test_live_notepad_gui_smoke`, `test_live_notepad_mid_step_stop_halts_under_1s`
- **Run Evals:** `backend\.venv\Scripts\python.exe -m pytest computer_use/evals/test_computer_use.py -m "not gui" -v` (hermetic) and `-m gui -v` (live GUI).
