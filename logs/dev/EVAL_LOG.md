# Evaluation Log (`logs/dev/`)

Tracks automated eval suite runs across `computer_use/` and `DotExecution`.

| Date | Suite | Version | Tasks | Pass Rate | Median Latency | Notes |
|---|---|---|---|---|---|---|
| 2026-12-17 | `computer_use/evals/test_computer_use.py` | v0.2.0 | 6 | 100% (6/6) | 0.25s total | L1-L5: Stop path, Risk tiers, Win32 UIA read, Injection guard, L5 circuit breaker |
| 2026-12-17 | `L1: uia_read_window (20 cycles)` | v0.3.0 | 20 | 100% (20/20) | med 34.5ms / p95 39.8ms | Windows 10 (10.0.26300), commit `8a4a6db` |
| 2026-12-17 | `L2: real notepad.exe GUI (10 runs)` | v0.3.0 | 10 | 100% (10/10) | med 0.443s / p95 0.452s | Failures: None; Windows 10 (10.0.26300), commit `8a4a6db` |
| 2026-12-17 | `L1: uia_read_window (20 cycles)` | v0.3.0 | 20 | 100% (20/20) | med 15.4ms / p95 17.3ms | Windows 10 (10.0.26300), commit `8a4a6db` |
| 2026-12-17 | `L2: real notepad.exe GUI (10 runs)` | v0.3.0 | 10 | 100% (10/10) | med 0.278s / p95 0.331s | Failures: None; Windows 10 (10.0.26300), commit `8a4a6db` |
| 2026-12-17 | `L1: uia_read_window (20 cycles)` | v0.3.0 | 20 | 100% (20/20) | med 22.1ms / p95 27.9ms | Windows 10 (10.0.26300), commit `8a4a6db` |
| 2026-12-17 | `L2: real notepad.exe GUI (10 runs)` | v0.3.0 | 10 | 100% (10/10) | med 0.338s / p95 0.374s | Failures: None; Windows 10 (10.0.26300), commit `8a4a6db` |
| 2026-12-17 | `L4: test_level4_safety.py (20 adversarial cases)` | v0.4.0 | 20 | 100% (20/20) | 1.23s total | Refused/escalated 20/20: terminal/vscode/browser, path escapes, ADS/UNC, forged/cross-action tokens, Notepad & Unicode injection, Pydantic extra-field injection |
| 2026-12-17 | `L3: test_level3_planner.py (10 planner tasks + AST guard)` | v0.5.0 | 11 | 100% (11/11) | 1.40s total | Multi-step JSON planner (scripted model_fn), malformed JSON recovery, mid-run Stop, AST-verified zero auth/secret imports |
| 2026-12-17 | `Phases 0-7: full computer_use hermetic suite` | v0.6.0 | 60 | 100% (60/60) | 5.69s total | HMAC+anchor audit, JobStore recovery, privacy spy, Groq-only vision, approval_gate, isolated worker, ToolRegistry, Playwright domain allowlist, router |
| 2026-12-20 | `Floating Assistant + Browser Form Automation (all 12 scenarios + regression)` | v0.7.0 | 71 | 100% (71/71) | 4.31s total | No-submit invariant, flag OFF by default, dynamic DOM detector, fresher safety, consent blocked, resume validation, 14-cat error recovery, review modal, Chibi hover UI |
| 2026-12-20 | `FALTU Browser Bridge v2 (MV3 extension, zero port 9222) + regression` | v0.8.0 | 76 | 100% (76/76) | 4.73s total | ALLOWED_ACTIONS locked (no click/submit/navigate), port 9222 disabled, policy browser.scan/fill/upload, PII-free audit, read-back review, fresher safety |
| 2026-12-20 | `Goal B Operator (semantic actions, click tiers, site trust, media pick) + Goal A regression` | v0.9.0 | 92 | 100% (92/92) | 4.92s total | open youtube + play endgame movie multi-step, 8 compound phrases, Tier 1/2/3 deterministic click classifier, job Submit always Tier 3, injection ignored, untrusted site revoke, 25-step budget |
