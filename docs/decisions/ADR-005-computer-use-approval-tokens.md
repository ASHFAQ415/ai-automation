# Architecture Decision Record 005: Cryptographic Approval Tokens for `computer_use/`

- **Status:** Accepted (2026-12-17)
- **Owner:** Mohd Ashfaq

## Context
Truthiness checks on `approval_token` allow any non-empty string to authorize mutating actions, and tokens not bound to a canonical action digest can be replayed across different targets or actions.

## Decision
1. **Token Format & Canonical Binding:** `nonce.exp.hmac_sha256` where `hmac_sha256` signs `nonce.exp.action_digest`, and `action_digest` is the SHA-256 of canonical sorted-key JSON (`action_type`, `target_app`, resolved case-folded `target_path` with NTFS ADS/UNC rejected, `payload`, `task_id`, `step_id`).
2. **Minting Isolation:** `issue_approval_token()` is restricted to the human approval channel (`computer_use/auth.py`). `controller.py`, `policy.py`, and `executor.py` are prohibited from importing `issue_approval_token` (enforced by automated test).
3. **Secret Storage:** Auto-generated 32-byte key stored outside the repo (`~/.gemini/secrets/cu_approval.key`), separate from backend secrets, never stored in `state.sqlite`, and never logged.
4. **Consume-Last & Single-Use:** All policy checks (`StopSignal`, allowlist, risk tier, injection, path scope, signature, expiry, digest) run **before** `consume_nonce()` records the nonce in `cu_used_nonces`.
5. **Retry Rule:** `run_step_with_recovery()` only retries non-mutating `READ_ONLY` steps; mutating actions require fresh human approval on retry.
