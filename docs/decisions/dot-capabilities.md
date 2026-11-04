# Phase 0.2 — Dot Capability & Side-Effect Inventory

**Date:** 2026-11-03  
**Status:** Complete  
**Reference:** [EXECUTION_PLAN.md](../EXECUTION_PLAN.md) — Step 0.2  

---

## 1. Classification Criteria

Each specialist dot has been evaluated based strictly on the actual execution code of its assigned blocks (`backend/app/blocks/*.py`) and runtime services, rather than its descriptive metadata:

- **`read-only`**: Only inspects files, searches the codebase, or queries databases/APIs without disk mutations or process execution.
- **`writes-files`**: Creates, updates, or deletes files on the file system (`write_code_file`, file open for write, PDF generation).
- **`runs-processes`**: Spawns external processes, shell commands, headless browsers, or test runners (pytest, Playwright, security scanners, build scripts).
- **`changes-git-or-deploy`**: Executes git commits, branches, merges, remotes, or deployment triggers (Vercel, Cloudflare, git operations).

---

## 2. 31-Dot Capability Matrix

| # | Dot ID | Classification | Assigned Mutating / Process Blocks | Justification from Implementation Code |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `lead` | `read-only` | None | Operates on Lead DB rows via async SQLAlchemy; does not touch files, processes, or git. |
| 2 | `build` | `writes-files`, `runs-processes` | `trigger_build` | Invokes `project_builder.py` which writes codebases to `projects/` and runs verification test harnesses. |
| 3 | `sales` | `writes-files` | `generate_invoice` | Generates PDF invoice deliverables and writes binary assets to disk via ReportLab. |
| 4 | `ops` | `read-only` | None | Pure telemetry aggregation and system health reporting. |
| 5 | `github_dev` | `changes-git-or-deploy` | `git_ops`, `write_code_file`, `run_automated_tests` | Commits/branches git repository, writes source code, executes pytest subprocesses. |
| 6 | `investigator` | `changes-git-or-deploy` | `git_ops` | Contains `GitOpsBlock` (capable of git branch/status/diff operations). |
| 7 | `tester` | `writes-files`, `runs-processes` | `write_code_file`, `run_automated_tests` | Generates test cases to disk and executes `pytest` test runner via subprocess. |
| 8 | `devops` | `changes-git-or-deploy` | `git_ops`, `write_code_file`, `security_scan` | Edits configuration/runners, runs security scanner, interacts with git. |
| 9 | `self_improving` | `changes-git-or-deploy` | `git_ops`, `write_code_file`, `run_automated_tests`, `security_scan` | Autonomous repair loop: writes surgical code patches, executes tests, stages/commits via git. |
| 10 | `opencode` | `changes-git-or-deploy` | `git_ops`, `write_code_file`, `run_automated_tests` | Senior developer dot: full read/write/test/git capabilities. |
| 11 | `planner` | `writes-files`, `runs-processes` | `write_code_file`, `run_automated_tests` | Scaffolds specs and tests into project directory; validates via test runner. |
| 12 | `researcher` | `read-only` | None | Web fetch and AST documentation inspection. |
| 13 | `reviewer` | `runs-processes` | `security_scan` | AST code inspection and security vulnerability rule execution. |
| 14 | `cleaner` | `writes-files`, `runs-processes` | `write_code_file`, `run_automated_tests` | Refactors source files and runs test suite to verify zero regressions. |
| 15 | `leadership` | `read-only` | None | High-level architectural and product review; no mutating tools. |
| 16 | `office_hours` | `read-only` | None | YC-style strategic wedge review; strictly conversational and read-only. |
| 17 | `design_critic` | `runs-processes` | `web_playwright_test` | Launches headless Chromium instance via Playwright to audit DOM and styles. |
| 18 | `deslop` | `writes-files`, `runs-processes` | `write_code_file`, `run_automated_tests` | Deduplicates shared libraries, edits files, verifies via pytest. |
| 19 | `cso` | `runs-processes` | `security_scan` | Runs OWASP and security compliance analyzers via `security_scan`. |
| 20 | `qa` | `runs-processes` | `web_playwright_test`, `run_automated_tests` | Spawns headless browser and automated pytest test runners. |
| 21 | `doc_engineer` | `writes-files` | `write_code_file` | Generates Diataxis documentation files (`.md`, `.rst`) on disk. |
| 22 | `instagram` | `writes-files` | `write_code_file`, `ig_publish_media`, `ig_send_dm` | Generates content assets to disk and communicates with Instagram Graph API. |
| 23 | `web_design` | `writes-files`, `runs-processes` | `write_code_file`, `web_generate_landing_page`, `web_playwright_test` | Scaffolds HTML/CSS/JS frontend files and validates with headless Playwright. |
| 24 | `spatial` | `writes-files`, `runs-processes` | `write_code_file`, `run_automated_tests` | Writes geospatial scripts and verifies with test execution. |
| 25 | `reverse_engineer` | `writes-files`, `runs-processes` | `write_code_file`, `run_automated_tests`, REA tools | Decompiles binaries, synthesizes cleanroom implementations, runs test suites. |
| 26 | `search` | `read-only` | None | Perplexica & SearXNG search queries and synthesis. |
| 27 | `growth` | `writes-files` | `write_code_file`, `generate_sitemap`, `setup_analytics` | Generates `sitemap.xml`, `robots.txt`, and analytics configuration files. |
| 28 | `grill` | `read-only` | None | Interactive Socratic interrogation; strictly conversational. |
| 29 | `find_skills` | `read-only` | None | Discovers and inspects installed agent skills; read-only. |
| 30 | `architect` | `changes-git-or-deploy` | `git_ops` | Includes `git_ops` for architectural branch analysis. |
| 31 | `intelligence` | `read-only` | None | Central coordination nexus; consumes read-only telemetry and audits. |

---

## 3. Summary & Guardrail Requirements for Phase 5

- **Read-Only Dots (9)**: `lead`, `ops`, `researcher`, `leadership`, `office_hours`, `search`, `grill`, `find_skills`, `intelligence`.  
  *No sandbox or approval required.*
- **Process Runners (4)**: `reviewer`, `design_critic`, `cso`, `qa`.  
  *Require process isolation and timeout gates.*
- **File Writers (4)**: `sales`, `doc_engineer`, `instagram`, `growth`.  
  *Require dry-run mode and sandbox target isolation.*
- **High-Risk Write + Process + Git Dots (14)**: `build`, `github_dev`, `investigator`, `tester`, `devops`, `self_improving`, `opencode`, `planner`, `cleaner`, `deslop`, `web_design`, `spatial`, `reverse_engineer`, `architect`.  
  *Require Phase 5 strict approvals (`routers/approvals.py`), sandbox staging (`sandbox_manager.py`), audit logs (`audit_logger.py`), and `dry_run: true` defaults.*

