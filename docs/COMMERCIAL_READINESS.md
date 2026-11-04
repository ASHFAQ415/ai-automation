# Commercial, Legal & License Framework

> **Platform:** Hermes Autonomous AI Lead-to-Sales & Project Builder Engine  
> **Author:** Mohd Ashfaq  
> **Version:** 2.0.0 (Production Release)  
> **Covers:** TOS, SOW Template, Billing, IP, GST/Tax, Licenses, SBOM

---

## 1. Standard Client Terms of Service (TOS)

### 1.1 Scope of Service
Hermes provides autonomous software engineering, rapid scaffolding, and custom software delivery. All projects are built to specifications approved in the client **Statement of Work (SOW)**.

### 1.2 Client Obligations
1. **Accurate Specifications:** The Client reviews and verifies the Project Goal Plan before authorizing the build.
2. **Acceptance Testing:** The Client agrees to test the delivered software within seven (7) calendar days of delivery notification.
3. **Environment Security:** The Client is solely responsible for security of their cloud environments, API keys, and production deployments.

### 1.3 Service Level & Warranties
- **Deterministic Gates:** Delivered software must pass the automated 13-point verification gate and domain acceptance tests before deployment.
- **Bug Fix Warranty:** Thirty (30) day warranty period following final milestone signoff covering defects violating the approved SOW.
- **No Guarantee of Third-Party APIs:** Hermes is not liable for outages or policy changes in external providers (OpenAI, Razorpay, WhatsApp, Stripe, Telegram, etc.).

---

## 2. Standard Statement of Work (SOW) Template

```markdown
# STATEMENT OF WORK (SOW)

**Engagement ID:** SOW-2026-{{LEAD_ID}}
**Date:** {{DATE}}
**Client Name / Entity:** {{CLIENT_NAME}} ({{COMPANY_NAME}})
**Agency:** Hermes AI Automation Studio (Mohd Ashfaq)

### 1. Project Title & Objective
**Title:** {{PROJECT_TITLE}}
**Objective:** {{PROJECT_OBJECTIVE}}

### 2. Deliverable Scope
- Production-ready FastAPI application (`main.py`)
- Interactive web UI (`index.html`, `styles.css`, `app.js`)
- Isolated configuration environment (`.env`)
- Local launch script (`run_local.bat`)
- Automated unit and acceptance test suites (`acceptance_tests.py`)
- Full Software Bill of Materials SBOM (`sbom.json`)

### 3. Exclusions (Out of Scope)
- Third-party merchant account verification or KYC approvals
- Hosting costs, domain name registrations, or cloud computing fees
- Maintenance beyond the 30-day post-delivery bug fix warranty

### 4. Milestone Schedule & Payment
- Milestone 1 (50% Advance Payment): Mobilization, scoping, and builder initiation
- Milestone 2 (50% Final): Delivery, verification gate report, source code transfer
```

---

## 3. Commercial Billing Terms

### 3.1 Staged Milestone Structure & Advance Payment

| Milestone | Trigger | Amount |
|---|---|---|
| **Mobilization Advance Payment (50%)** | `STATUS: PLAN_APPROVED` | Invoiced before build starts |
| **Final Balance (50%)** | `STATUS: DEMO_READY` (13-point gates passed) | Full source code transferred on settlement |

### 3.2 Minimum Engagement Thresholds
- Standard rapid turnaround deliverables: ₹25,000 / $350 USD minimum.
- Custom multi-system integrations: ₹50,000 / $700 USD minimum.

### 3.3 Refund & Cancellation Policy

| Scenario | Policy |
|---|---|
| Cancel before Milestone 1 payment | No charges, proposal marked `CANCELLED` |
| Cancel after Milestone 1 (in-build) | 50% mobilization fee non-refundable |
| Delivery fails SOW acceptance after 2 remediation attempts | Client released from Milestone 2 obligation |

---

## 4. Intellectual Property (IP) Ownership

### 4.1 Client Deliverable Ownership
Upon 100% full payment (Milestones 1 & 2), the Client receives exclusive, perpetual, worldwide ownership of:
- Custom business logic, data schemas, and domain algorithms created specifically for the project.
- Frontend designs, branding assets, and custom copy generated for the deliverable.

### 4.2 Agency Background IP Reservation
Hermes and Mohd Ashfaq retain exclusive ownership of:
- The Hermes Autonomous Engine, graph architecture, state machine orchestrators, prompt chains, and builder scaffolding algorithms.
- Reusable libraries, utility modules, and open-source infrastructure components licensed under permissive terms (MIT/BSD/Apache-2.0).

---

## 5. Configurable Invoice & Tax Disclaimers

### 5.1 GST — India (Domestic)
- **SAC Code 998314** (Information Technology Services) — 18% GST applies.
- Invoices delineate CGST (9%) + SGST (9%) or IGST (18%).
- B2B software services to overseas clients: Zero-Rated Export (LUT), exempt from GST, subject to FIRC compliance.

### 5.2 Currency & Payment Processing
- Quotations and invoices display both INR (₹) and USD ($) equivalents.
- Razorpay / Stripe automatically convert at prevailing bank exchange rates.
- Invoices generated via `invoice_service.py` (ReportLab PDF), cryptographically signed in the `audit_log` table.

---

## 6. Dispute Resolution & Governing Law

This agreement is governed by the laws of India. Disputes arising from engagements under this framework shall be subject to the exclusive jurisdiction of competent courts in **Hyderabad / Telangana, India**.

---

## 7. Software License Inventory (SBOM)

All platform core dependencies are **permissive only** (MIT, Apache-2.0, BSD-3-Clause). Zero copyleft contamination (GPL/AGPL).

### 7.1 Platform Core Dependencies

| Package | Min Version | License | Commercial Use |
|---|---|---|---|
| **FastAPI** | `>=0.115.0` | MIT | ✅ Full commercial rights |
| **Uvicorn** | `>=0.32.0` | BSD-3-Clause | ✅ Full commercial rights |
| **Pydantic** | `>=2.10.0` | MIT | ✅ Full commercial rights |
| **SQLAlchemy** | `>=2.0.36` | MIT | ✅ Full commercial rights |
| **AioSQLite** | `>=0.20.0` | MIT | ✅ Full commercial rights |
| **Python-Dotenv** | `>=1.0.1` | BSD-3-Clause | ✅ Full commercial rights |
| **HTTPX** | `>=0.28.0` | BSD-3-Clause | ✅ Full commercial rights |
| **ReportLab** | `>=4.0.0` | BSD-3-Clause | ✅ Commercial PDF generation |
| **Playwright** | `>=1.40.0` | Apache-2.0 | ✅ Full commercial rights |
| **Pytest** | `>=8.0.0` | MIT | ✅ Test tooling |
| **Pytest-Asyncio** | `>=0.24.0` | Apache-2.0 | ✅ Test tooling |
| **Ruff** | `>=0.8.0` | MIT | ✅ Static analysis |
| **Bandit** | `>=1.7.0` | Apache-2.0 | ✅ Security scanning |

### 7.2 Client Deliverable Dependency Standard

Generated projects in `projects/` use a minimal, zero-copyleft dependency footprint:
```text
fastapi>=0.115.0      # MIT License
uvicorn>=0.32.0       # BSD-3-Clause License
pydantic>=2.10.0      # MIT License
python-dotenv>=1.0.1  # BSD-3-Clause License
httpx>=0.28.0         # BSD-3-Clause License
```

### 7.3 Automated SBOM Generation

```python
from app.services.sbom_inspector import generate_cyclonedx_sbom

# Generates CycloneDX 1.5 JSON SBOM for any client project
sbom = generate_cyclonedx_sbom(project_dir=Path("projects/client_project_1"))
```

Deliverables export `sbom.json` during the 13-point build verification gate for immediate compliance documentation.
