# Software Bill of Materials & License Inventory

> **Platform:** Hermes Autonomous Engineering Platform  
> **Author:** Mohd Ashfaq  
> **Classification:** Permissive Commercial Dependency Audit  

---

## 1. Core Permissive Stack

All dependencies in this platform and generated client projects are under strictly **Permissive** open-source licenses (MIT, Apache-2.0, BSD-3-Clause).

| Package | Version | License | Category |
|---|---|---|---|
| **FastAPI** | `>=0.115.0` | MIT | Permissive Web Framework |
| **Uvicorn** | `>=0.32.0` | BSD-3-Clause | Permissive ASGI Server |
| **Pydantic** | `>=2.10.0` | MIT | Permissive Data Validation |
| **SQLAlchemy** | `>=2.0.36` | MIT | Permissive ORM |
| **HTTPX** | `>=0.28.0` | BSD-3-Clause | Permissive Async Client |

---

## 2. CycloneDX 1.5 JSON SBOM Standards

Every client deliverable generated in `projects/` exports a standard **CycloneDX** 1.5 JSON Software Bill of Materials (`sbom.json`) via `sbom_inspector.py`.
