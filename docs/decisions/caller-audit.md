# Phase 0.1 & Phase 1.4 — Caller Audit: Dot Ingress & Migration Tracker

**Date:** 2026-11-03  
**Status:** All Runtime Callers Migrated to `run_dot()`  
**Reference:** [EXECUTION_PLAN.md](../EXECUTION_PLAN.md) — Steps 0.1 & 1.4  

---

## 1. Executive Summary

A comprehensive scan across `backend/`, `frontend/`, `scripts/`, and `tests/` was performed using pattern matching on `execute_dot`, `DOTS[`, `DOTS.get`, `/api/dots`, and `route_and_execute`.

- All runtime callers have been successfully migrated to `dot_service.run_dot()`.
- The silent `DOTS["lead"]` fallback on line 1206 of `dots_engine.py` was **deleted**. Unmatched file routing now raises `DotNotFoundError`.
- No runtime caller outside `dot_service.py` calls `execute_dot()` directly.

---

## 2. Caller Inventory & Migration Status

| File Path | Line(s) | Function / Context | Target Dot Passed | Relies on `lead` Fallback? | Phase 1 Migration Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `backend/app/cli/vibe_team.py` | 29 | `dispatch_to_dot()` | Canonical dot name | No | **MIGRATED**: Calls `run_dot()` |
| `backend/app/cli/vibe_team.py` | 404 | Interactive REPL fallback | `classify_intent` result | No | **MIGRATED**: Calls `run_dot()` |
| `backend/app/routers/dots.py` | 43 | `GET /api/dots` (list_dots) | All keys in `DOTS` | No | **COMPLETE**: Read-only metadata |
| `backend/app/routers/dots.py` | 69 | `GET /api/dots/{dot_name}` | `normalized` | No | **COMPLETE**: Read-only metadata (404 on missing) |
| `backend/app/routers/dots.py` | 99 | `POST /api/dots/dispatch` | `payload.dot_name` | No | **MIGRATED**: Calls `run_dot()` + catches `DotError` |
| `backend/app/routers/graph.py` | 113 | `GET /api/graph/topology` | `dot_key` via `DOTS.get()` | No | **COMPLETE**: Read-only metadata inspection |
| `backend/app/services/dots_engine.py` | 1106 | `execute_dot()` | `dot_name` parameter | No | **WRAPPED**: Wrapped exclusively by `run_dot()` |
| `backend/app/services/dots_engine.py` | 1157 | `route_and_execute()` | `classify_intent()` result | No | **MIGRATED**: Routes via `run_dot()` |
| `backend/app/services/dots_engine.py` | 1181 | `get_specialist_dot_for_file()` | Tester routing | No | **REFACTORED**: Returns tester or build dot |
| `backend/app/services/dots_engine.py` | 1191 | `get_specialist_dot_for_file()` | Web design routing | No | **REFACTORED**: Returns web_design or build dot |
| `backend/app/services/dots_engine.py` | 1195 | `get_specialist_dot_for_file()` | Doc engineer routing | No | **REFACTORED**: Returns doc_engineer or build dot |
| `backend/app/services/dots_engine.py` | 1199 | `get_specialist_dot_for_file()` | DevOps routing | No | **REFACTORED**: Returns devops or build dot |
| `backend/app/services/dots_engine.py` | 1203 | `get_specialist_dot_for_file()` | OpenCode routing | No | **REFACTORED**: Returns opencode or build dot |
| `backend/app/services/dots_engine.py` | 1206 | `get_specialist_dot_for_file()` | Unmatched file extension | **NO MORE** | **FALLBACK DELETED**: Raises `DotNotFoundError` |
| `backend/app/services/self_improving_hub.py` | 204 | `run_autonomous_hub_loop()` | `"self_improving"` | No | **MIGRATED**: Calls `run_dot()` |
| `backend/app/services/telegram_bot.py` | 790 | Telegram chat fallback | `user_msg` to `route_and_execute` | No | **MIGRATED**: Delegates to `route_and_execute` -> `run_dot()` |
| `backend/scripts/run_instagram_demo.py` | 31 | Demo script | None | No | **CLEANED**: Unused `execute_dot` import removed |
| `backend/tests/test_dot_service.py` | 1-130 | Unit test suite | All test cases | No | **COMPLETE**: 7/7 tests passing |
| `backend/tests/test_dots_engine.py` | 1-160 | Regression test suite | Explicit dot names | No | **COMPLETE**: 9/9 tests passing |
| `backend/tests/test_dots_smoke.py` | 1-250 | Smoke test suite | Explicit dot names | No | **COMPLETE**: 12/12 tests passing |

---

## 3. Migration Verification Evidence

1. **Zero Raw `execute_dot()` Callers in Runtime App:**
   ```powershell
   Get-ChildItem backend/app -Recurse -Include *.py | Select-String -Pattern "execute_dot\("
   # Output: Only dots_engine.py (definition) and dot_service.py (wrapper)
   ```
2. **Deterministic Test Verification:**
   ```powershell
   pytest tests/test_dot_service.py tests/test_dots_engine.py tests/test_dots_smoke.py
   # Output: 28 passed in 5.82s
   ```
