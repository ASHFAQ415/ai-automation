# ADR: FALTU Product Wedge — AI Software Delivery Desk

**Status:** ACCEPTED  
**Date:** 2026-11-05  
**Deciders:** Mohd Ashfaq  

---

## Context

FALTU has 31 registered specialist Dots, a Lead-to-Cash DAG engine, Telegram approval flow, payment integration, and a project-builder pipeline. The question is: **what is the single measurable product it should prove first?**

Research review (3 November 2026, 32 sources) confirmed that the strongest initial position is a governed **AI Software Delivery Desk** — an AI-powered operation that takes an inbound client request all the way to a delivered, tested, invoiced software project.

---

## Decision

**Primary use case for V1.0:** AI Software Delivery Desk for a solo digital agency or automation consultancy.

---

## Customer Journey (10 steps)

| Step | Actor | Description | Human Gate? |
|---|---|---|---|
| 1. Capture | FALTU | Receive lead via Telegram / WhatsApp / webhook | No |
| 2. Qualify | FALTU | Detect duplicates, classify request, estimate budget/urgency | No |
| 3. Discover | FALTU | Ask follow-up questions, produce requirements brief | No |
| 4. Scope | FALTU | Draft proposal: milestones, risks, assumptions, estimate | No |
| 5. Approve | **Human** | Approve scope, price, contract terms | **YES — mandatory** |
| 6. Plan | FALTU | Convert brief to task graph, acceptance tests, work breakdown | No |
| 7. Build | FALTU | Assign tasks to specialist Dots (architecture, frontend, backend, DB) | No |
| 8. Verify | FALTU | Run tests, static analysis, Playwright, security scan, acceptance gate | No |
| 9. Deliver | **Human** | Approve production deployment and handover | **YES — mandatory** |
| 10. Close | FALTU | Generate invoice, capture feedback, schedule follow-up | No |

---

## Actors

| Actor | Role |
|---|---|
| **Customer** | Submits inbound request via Telegram, WhatsApp, or web form |
| **Mohd Ashfaq** | Reviews proposals, approves pricing, approves delivery |
| **FALTU** | Qualifies, plans, builds, verifies, delivers, invoices |

---

## Expected Artifacts per Step

| Step | Artifact |
|---|---|
| Discover | `requirements_brief.md` |
| Scope | `proposal.md` (milestones, price, risks) |
| Plan | `task_graph.json` + `acceptance_tests.py` |
| Build | Source code + `run_local.bat` + `requirements.txt` |
| Verify | `test_report.json` + Playwright screenshots |
| Deliver | `release_package.zip` + `handover_guide.md` |
| Close | `invoice.pdf` + `feedback_summary.md` |

---

## Success Metrics (V1.0)

| Metric | Target |
|---|---|
| Lead qualification precision | > 90% (human correction < 10%) |
| Time to approved scope | < 2 hours |
| Proposal acceptance rate | > 60% |
| First-pass build acceptance rate | > 70% |
| Escaped defect rate after delivery | < 5% |
| Human intervention minutes per project | < 30 min |
| Cost per delivered project | < \$2.00 (model cost) |
| Median project cycle time | < 4 hours |
| Policy/approval violations | 0 |

---

## Out of Scope for V1.0

- Multi-tenant platform (more than one operator)
- GUI / browser automation
- Marketplace for third-party Dots
- Self-improvement loop
- Enterprise SSO / RBAC

---

## Consequences

- All Stages 2-10 must demonstrably serve this workflow.
- New Dots may only be added if they serve a gap in this workflow.
- The evaluation harness (Stage 4) seeds tasks from this workflow's 10 steps.

