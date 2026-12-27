# ADR-003: Linter Scope and Enforcement Strategy

**Date:** 2026-11-04  
**Status:** Accepted (Option B)  
**Deciders:** Mohd Ashfaq, Antigravity Architecture Team  
**Consulted:** Phase 8A One-Shot Execution Specification  

---

## 1. Context & Problem Statement

Running full, unconstrained `ruff check backend` across the entire codebase enforced stylistic, formatting, and opinionated rules (e.g. line length, docstring formats, complexity) across evolving prototype dots and historical scripts, creating high noise and blocking CI pipelines on trivial whitespace rather than functional defects.

Two options were evaluated:
- **Option A:** Fix or suppress all ~1,000+ stylistic and linting warnings across all rules.
- **Option B:** Restrict blocking CI and verification gates to syntax errors, runtime bugs, and undefined names (`--select E9,F`), keeping CI deterministic and zero-failure, while allowing stylistic refactoring to proceed iteratively.

---

## 2. Decision Outcome

We select **Option B**:
- The blocking Ruff command in `.github/workflows/ci.yml` and `verify_8a.ps1` (Gate G1) is configured to:
  ```bash
  ruff check --select E9,F backend
  ```
- All syntax errors (E9) and Pyflakes code defects / undefined names / unused imports (F) must be completely resolved (zero errors).
- Stylistic linters may be run non-blockingly during local development.

---

## 3. Consequences

### Positive
- Strict, zero-tolerance enforcement against real runtime bugs (undefined variables, invalid syntax, broken imports).
- CI remains green and dependable without false-positive failures on formatting.
- Deterministic automated verification locally and in CI.

### Negative / Risks
- Code formatting and stylistic conventions (e.g. Black/Flake8 style) must be maintained via pre-commit or non-blocking linters.

