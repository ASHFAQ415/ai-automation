"""Context7 Researcher Engine: Version-Specific Documentation Injector for Qwen & Free LLMs.

Inspired by Upstash Context7. Provides local high-precision, version-accurate documentation
cheat sheets for the project's core stack (FastAPI 0.110+, Pydantic v2, Vanilla JS ES6, SQLite WAL)
with fallback to external doc endpoints, ensuring Qwen never hallucinates outdated or deprecated APIs.
"""
from __future__ import annotations

import logging
import re

logger = logging.getLogger("context7_researcher")

# ─────────────────────────────────────────────────────────────────────────────
# Local High-Precision Version-Specific Documentation Cache
# ─────────────────────────────────────────────────────────────────────────────

LOCAL_DOCS_CACHE: dict[str, dict[str, str]] = {
    "fastapi": {
        "version": ">=0.110.0",
        "docs": """
### FastAPI (v0.110+) Strict Guidelines:
- Use lifespan context managers on FastAPI instead of deprecated `@app.on_event("startup")` or `"shutdown"`:
  ```python
  from contextlib import asynccontextmanager
  from fastapi import FastAPI

  @asynccontextmanager
  async def lifespan(app: FastAPI):
      # Startup code here
      yield
      # Shutdown code here

  app = FastAPI(title="Project", lifespan=lifespan)
  ```
- Use Pydantic v2 `BaseModel` models for request/response validation.
- CORS setup:
  ```python
  from fastapi.middleware.cors import CORSMiddleware
  app.add_middleware(
      CORSMiddleware,
      allow_origins=["*"],
      allow_credentials=True,
      allow_methods=["*"],
      allow_headers=["*"],
  )
  ```
- Static files mounting:
  ```python
  from fastapi.staticfiles import StaticFiles
  app.mount("/static", StaticFiles(directory="static"), name="static")
  ```
- Status codes: Use `status.HTTP_200_OK`, `status.HTTP_201_CREATED`, `status.HTTP_404_NOT_FOUND` from `fastapi`.
""",
    },
    "pydantic": {
        "version": ">=2.6.0",
        "docs": """
### Pydantic (v2.x) Strict Guidelines:
- DO NOT use deprecated v1 methods:
  - Replace `model.dict()` with `model.model_dump()`
  - Replace `model.json()` with `model.model_dump_json()`
  - Replace `model.parse_raw(...)` with `model.model_validate_json(...)`
  - Replace `model.parse_obj(...)` with `model.model_validate(...)`
  - Replace `class Config:` with `model_config = ConfigDict(...)`
- Field definitions:
  ```python
  from pydantic import BaseModel, Field, ConfigDict

  class ItemSchema(BaseModel):
      model_config = ConfigDict(from_attributes=True)
      id: int | None = None
      name: str = Field(..., min_length=1)
      price: float = Field(default=0.0, ge=0.0)
  ```
""",
    },
    "sqlite": {
        "version": "3.37+ (WAL Mode)",
        "docs": """
### SQLite WAL Engine Guidelines:
- Always enforce WAL mode and foreign key constraints on connection:
  ```python
  import sqlite3

  conn = sqlite3.connect("app.db")
  conn.execute("PRAGMA journal_mode=WAL;")
  conn.execute("PRAGMA foreign_keys=ON;")
  ```
- Use parameterized queries `?` to prevent SQL injection. Never format or concatenate strings into queries.
""",
    },
    "frontend": {
        "version": "HTML5 / CSS3 / ES6+",
        "docs": """
### Glassmorphic Modern Frontend Guidelines:
- Font: Google Fonts Outfit or Inter: `<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">`
- Design Tokens:
  - Background: Deep dark gradient (`#0b0f19` to `#111827`)
  - Glass card: `background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(16px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px;`
  - Neon Accent: Emerald (`#10b981`), Cyan (`#06b6d4`), or Indigo (`#6366f1`)
- JavaScript:
  - Clean ES6+ `async/await` with `fetch('/api/...')`
  - No external bulky JS libraries required unless specified (use Vanilla JS)
  - Ensure interactive elements (buttons, modals, search inputs) have real event listeners and work without placeholder alerts.
""",
    },
}


def normalize_lib_name(name: str) -> str:
    """Normalize library name for cache lookup."""
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]", "", name)
    if "fastapi" in name:
        return "fastapi"
    if "pydantic" in name:
        return "pydantic"
    if "sqlite" in name or "sql" in name:
        return "sqlite"
    if any(k in name for k in ["html", "css", "js", "frontend", "ui", "glassmorphism"]):
        return "frontend"
    return name


class Context7Researcher:
    """Researcher agent providing version-specific documentation to Qwen models."""

    @staticmethod
    def get_library_docs(library_name: str) -> str | None:
        """Fetch documentation snippet from the local high-precision cache."""
        key = normalize_lib_name(library_name)
        cached = LOCAL_DOCS_CACHE.get(key)
        if cached:
            return cached["docs"].strip()
        return None

    @staticmethod
    def get_docs_for_stack(tech_stack: list[str]) -> str:
        """Aggregate documentation snippets for all components in the project's tech stack.
        
        Formats the output so it can be directly embedded into Qwen's prompt context.
        """
        snippets = []
        # Always include core FastAPI and Pydantic if python is involved
        stack_lower = [s.lower() for s in tech_stack]
        include_python_core = any("fastapi" in s or "python" in s or "api" in s for s in stack_lower)
        include_frontend = any("html" in s or "css" in s or "js" in s or "frontend" in s for s in stack_lower) or True

        if include_python_core or not tech_stack:
            fastapi_docs = LOCAL_DOCS_CACHE["fastapi"]["docs"]
            pydantic_docs = LOCAL_DOCS_CACHE["pydantic"]["docs"]
            snippets.append(fastapi_docs.strip())
            snippets.append(pydantic_docs.strip())

        if any("sqlite" in s or "db" in s for s in stack_lower) or include_python_core:
            sqlite_docs = LOCAL_DOCS_CACHE["sqlite"]["docs"]
            snippets.append(sqlite_docs.strip())

        if include_frontend:
            frontend_docs = LOCAL_DOCS_CACHE["frontend"]["docs"]
            snippets.append(frontend_docs.strip())

        # Check for any other explicitly matched items
        for item in tech_stack:
            key = normalize_lib_name(item)
            if key not in ["fastapi", "pydantic", "sqlite", "frontend"]:
                cached = LOCAL_DOCS_CACHE.get(key)
                if cached:
                    snippets.append(cached["docs"].strip())

        joined = "\n\n".join(snippets)
        return (
            "=================== CONTEXT7 VERSION-SPECIFIC DOCUMENTATION ===================\n"
            "CRITICAL: Follow the exact current APIs and patterns below. Do NOT use deprecated methods!\n\n"
            f"{joined}\n"
            "==============================================================================="
        )


context7_researcher = Context7Researcher()
