# Decision Record: TEST_MODE Audit & Fail-Closed Hardening

**Date:** 2026-11-04  
**Status:** Approved / Enforced  
**Context:** P5 Security Finding — `TEST_MODE` must fail closed outside pytest environments to prevent unauthorized access, fake payments, and in-process execution of arbitrary generated code.

---

## 1. Classification Policy

- **Class A (Mock Provider / Dry-run):** Swaps in a mock provider (Figma, Instagram, WhatsApp, LLM) and sends nothing real. Class A branches must emit a startup warning if enabled outside pytest, and results must include an explicit `mock` or `simulated` indicator.
- **Class B (Security Bypass):** Skips or short-circuits auth, signature verification, payment gates, or sandboxed execution. **MUST** use `bypass_allowed()` (which strictly requires `settings.TEST_MODE` AND `under_pytest()`).
- **Class C (Environment / Config / Doc):** Metadata labeling (e.g. observability environment tag "test" vs "production"), imports, configuration parsing, comments, or documentation.

---

## 2. Audit Table

| file:line | class | reason |
|---|---|---|
| backend/app/config.py:35 | C | Config attribute definition |
| backend/app/config.py:36 | C | Config env parser |
| backend/app/config.py:212 | C | bypass_allowed function definition |
| backend/app/config.py:213 | C | bypass_allowed docstring |
| backend/app/config.py:214 | C | bypass_allowed return statement |
| backend/app/dependencies.py:13 | C | import bypass_allowed |
| backend/app/dependencies.py:32 | B | require_api_key auth bypass |
| backend/app/routers/instagram.py:208 | A | Instagram connection status indicator |
| backend/app/routers/payments.py:16 | C | import bypass_allowed |
| backend/app/routers/payments.py:163 | B | Mock webhook payment gate |
| backend/app/routers/payments.py:193 | B | Webhook test_mode parameter |
| backend/app/routers/payments.py:204 | C | Simulator endpoint docstring |
| backend/app/routers/payments.py:206 | B | Sandbox simulator UI gate |
| backend/app/services/build_verifier.py:27 | C | import bypass_allowed |
| backend/app/services/build_verifier.py:161 | B | In-process module loading gate |
| backend/app/services/build_verifier.py:162 | C | In-process loading error message text |
| backend/app/services/build_verifier.py:352 | B | In-process verification mode switch |
| backend/app/services/figma_provider.py:175 | A | Mock Figma provider instantiation |
| backend/app/services/instagram_provider.py:190 | A | Mock Instagram insights |
| backend/app/services/instagram_provider.py:276 | A | Mock Instagram DM response |
| backend/app/services/llm_service.py:49 | C | LLM service comment |
| backend/app/services/llm_service.py:50 | A | Mock LLM response provider |
| backend/app/services/mock_providers.py:4 | C | Mock providers module docstring |
| backend/app/services/observability.py:198 | C | Observability environment label |
| backend/app/services/payment_service.py:17 | C | import bypass_allowed |
| backend/app/services/payment_service.py:66 | C | test_mode argument default |
| backend/app/services/payment_service.py:79 | B | is_test_env calculation |
| backend/app/services/payment_service.py:80 | B | Mock provider gate |
| backend/app/services/payment_service.py:81 | C | Mock provider security log |
| backend/app/services/payment_service.py:84 | B | Razorpay signature verification bypass check |
| backend/app/services/payment_service.py:217 | B | Live Razorpay link creation bypass |
| backend/app/services/whatsapp_provider.py:6 | C | WhatsApp provider docstring |
| backend/app/services/whatsapp_provider.py:114 | A | Mock WhatsApp provider instantiation |
| backend/scripts/generate_user_guide_pdf.py:87 | C | PDF user manual safety warning |
