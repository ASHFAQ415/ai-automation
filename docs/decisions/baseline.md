# Phase 0.4 — Test & Coverage Baseline

**Date:** 2026-11-03  
**Status:** Complete  
**Reference:** [EXECUTION_PLAN.md](../EXECUTION_PLAN.md) — Step 0.4  

---

## 1. Test Execution Command

Executed from repository workspace:
```powershell
cd backend
..\backend\.venv\Scripts\python.exe -m pytest -q
```

---

## 2. Test Baseline Results

- **Total Tests Collected:** 195
- **Passed:** 189
- **Failed:** 6
- **Pass Rate:** 96.9%
- **Warnings:** 2 (Starlette `httpx` deprecation & AnyIO `BlockingPortal` alias)
- **Duration:** 52.29 seconds
- **Coverage Tool Status:** `pytest-cov` is not pre-installed in `.venv`. Coverage percentage cannot be measured until `pytest-cov` is added to dev requirements in Phase 6.

---

## 3. Baseline Failure Breakdown

| Test Name | File | Failure Cause | Resolution Plan |
| :--- | :--- | :--- | :--- |
| `test_loopback_does_not_bypass_admin_auth_or_disclose_key` | `backend/tests/test_api_auth.py` | `assert 200 == 401` — `dependencies.py` had an eager check on `"pytest" in sys.modules` that short-circuited auth for all test requests. | Fix in Phase 1/2: Remove pytest global bypass so auth dependencies are authentically tested. |
| `test_hermes_service_key_is_limited_to_typed_read_tools` | `backend/tests/test_api_auth.py` | `assert 200 == 401` — Same auth bypass caused by `"pytest" in sys.modules`. | Resolved by same auth dependency cleanup. |
| `test_all_registered_blocks_smoke_test_input` | `backend/tests/test_blocks_registry.py` | Block input schema validation mismatch on specialized blocks. | Address during block contract audits. |
| `test_leadership_ceo_and_eng_review` | `backend/tests/test_dev_team_pipeline.py` | `AttributeError: 'list' object has no attribute 'get'` at line 359 when parsing LLM JSON list response. | Ensure JSON parser in `dev_team_pipeline.py` safely unpacks dict vs list. |
| `test_multi_provider_fallback_cascade` | `backend/tests/test_llm_provider.py` | Fallback cascade mock assertion check mismatch. | Adjust mock expectation in test suite. |
| `test_autoplan_unified_pipeline` | `backend/tests/test_vibe_team_gstack.py` | Same `dev_team_pipeline.py:359` list parsing issue. | Resolved with dev team pipeline fix. |

---

## 4. Quality Floor Target

- Current working baseline: **189 passing tests**.
- Target after Phase 1 & 2: **100% pass rate (195/195) + new dot execution test suites**.
- Target coverage floor: To be locked in Phase 6 once `pytest-cov` is installed.

