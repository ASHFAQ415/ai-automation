# 📚 Documentation Index

> **Platform:** F.A.L.T.U Autonomous AI Lead-to-Sales & Project Builder Engine  
> **Author:** Mohd Ashfaq | **Version:** 2.0.0

This folder contains all technical and commercial documentation for the project. Start here.

---

## 📂 Documents at a Glance

| File | Contents | When to Read |
|---|---|---|
| [PROJECT_SOUL.md](../PROJECT_SOUL.md) | Complete up-to-date nervous system map: all 4 pillars, 15 routers, 35 Dots, Chibi companion, GATE 2027 War Room, and Luffy 3D pipeline | First-stop onboarding & full system orientation |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | Master DAG topology, Mermaid diagrams, multi-agent state machine, 13-point verification gates, node specs | Understanding system design or onboarding |
| [STATUS.md](./STATUS.md) | Phase-by-phase implementation ledger (Phases 0–10), task checklist, metric summary, resumability guide | Checking what's done and what's next |
| [FALTU_SUPERINTELLIGENCE_PLAN.md](./FALTU_SUPERINTELLIGENCE_PLAN.md) | Strategic roadmap to evolve the project into a deeper reasoning, memory, and verification architecture aligned with the FALTU vision | Planning the next intelligence upgrade |
| [DEPLOYMENT.md](./DEPLOYMENT.md) | External credential prerequisites, local Windows (NSSM), VPS (systemd/Cloudflare), Podman containers, smoke tests | Setting up or deploying the system |
| [COMMERCIAL.md](./COMMERCIAL.md) | TOS, SOW template, billing milestones, IP ownership, GST/tax disclaimers, license SBOM, CycloneDX | Commercial engagements and compliance |
| [INTEGRATIONS.md](./INTEGRATIONS.md) | OSS tool manifest (Trivy, Semgrep, llama.cpp, Prometheus), design skills (Emil Kowalski, Impeccable, Taste-Skill), deliberately excluded tools | Evaluating dependencies or extending the system |

---

## 🚀 Quick Reference — Project Root

```
ai automation/
├── README.md                  ← Project overview & quick start
├── AGENTS.md                  ← Autonomous agent instruction manifest (required)
├── run_system.bat             ← 1-click: boots Ollama + FastAPI + Telegram + Browser
├── run_tests.bat              ← 1-click: runs full pytest regression suite
├── run_local.bat              ← Minimal local backend launch
├── .env.example               ← Environment variables template
├── index.html                 ← Public-facing web showcase portal
│
├── docs/                      ← 📚 YOU ARE HERE
│
├── backend/                   ← ⚙️ FastAPI + Autonomous Engine
│   ├── main.py                ← FastAPI app lifespan + Telegram ingress
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── app/
│   │   ├── blocks/            ← Typed ReAct tool blocks (REA reverse engineering, spatial, web design, 35+ total)
│   │   ├── graph/             ← DAG state machine: dag_engine.py, nodes.py, state.py
│   │   ├── routers/           ← REST API handlers (13 routers)
│   │   ├── services/          ← Agent engines: Dots, ReAct, AutoPilot, LLM, Scheduler
│   │   │   ├── web_design/    ← WebDesignDot + Emil/Impeccable/Taste skills + Playwright
│   │   │   └── instagram/     ← InstagramDot engine + 26 hook formulas
│   │   ├── config.py
│   │   ├── database.py        ← Async SQLAlchemy + SQLite WAL
│   │   ├── models.py          ← ORM models: Lead, Project, Skill, Invoice, Job
│   │   └── schemas.py
│   ├── scripts/               ← Demo runners, supervisor, service installer
│   └── tests/                 ← 33+ pytest suites
│
├── frontend/                  ← Brain Hub Dashboard UI
│   ├── brain_hub.html         ← Live agent operator console
│   ├── command_center.html    ← Advanced control interface
│   ├── app.js
│   └── styles.css
│
├── api/                       ← Vercel serverless endpoints
│   └── contact.js
│
├── hermes/                    ← Reference agent framework (external, read-only)
│
└── projects/                  ← Generated client deliverables (auto-created)
```

---

## 🤖 Key System Entrypoints

| Entry Point | Purpose |
|---|---|
| `backend/main.py` | FastAPI app, lifespan hooks, Telegram bot startup |
| `backend/app/services/dots_engine.py` | All 10 specialized Dots definitions + intent classifier |
| `backend/app/graph/dag_engine.py` | DAG execution engine |
| `backend/app/graph/nodes.py` | All 9 graph node implementations |
| `backend/app/blocks/web_design_blocks.py` | 9 WebDesignDot typed blocks |
| `backend/app/services/web_design/engine.py` | Landing page + design system generator |
| `backend/app/services/instagram/engine.py` | Instagram content automation engine |
| `backend/app/services/dots_engine.py` | Multi-agent routing & session memory |

---

## 🧪 Running Tests

```powershell
# Full regression suite
backend\.venv\Scripts\python.exe -m pytest backend/tests/ -v

# Web design only (Emil, Impeccable, Taste, Figma, Playwright)
backend\.venv\Scripts\python.exe -m pytest backend/tests/test_web_design_dot.py -v

# Instagram dot
backend\.venv\Scripts\python.exe -m pytest backend/tests/test_instagram_dot.py -v
```

---

## 📞 Maintainer

**Mohd Ashfaq** — [GitHub @ASHFAQ415](https://github.com/ASHFAQ415)  
Telegram Bot: [@Preetikaa_bot](https://t.me/Preetikaa_bot)
