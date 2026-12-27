"""Tests for Stage 5 — Project Memory (Episodic + Working).

Covers:
- Storing and retrieving provenance-tracked project facts
- Isolation: zero cross-project leakage
- Fact type filtering and keyword search
- Working memory lifecycle (set, get, has, clear)
"""
from __future__ import annotations

import pytest

from app.database import AsyncSessionLocal, init_db
from app.services.project_memory.episodic import retrieve_facts, store_fact
from app.services.project_memory.working import WorkingMemory


def test_working_memory_lifecycle():
    """Verify in-process working memory operations."""
    wm = WorkingMemory()
    assert wm.all() == {}

    wm.set("current_task", "eval_q1")
    wm.set("budget_max", 500)
    assert wm.get("current_task") == "eval_q1"
    assert wm.has("budget_max") is True
    assert wm.has("nonexistent") is False

    val = wm.pop("budget_max")
    assert val == 500
    assert wm.has("budget_max") is False

    wm.clear()
    assert wm.all() == {}


@pytest.mark.asyncio
async def test_store_and_retrieve_fact():
    """Verify persisting and querying project facts with keyword filtering."""
    await init_db()

    async with AsyncSessionLocal() as session:
        await store_fact(
            project_id="proj_alpha",
            source="user",
            content="Client requires dark glassmorphism styling and high-contrast typography.",
            fact_type="design_requirement",
            db=session,
        )
        await store_fact(
            project_id="proj_alpha",
            source="architect",
            content="Database must use SQLite with WAL mode enabled.",
            fact_type="architecture",
            db=session,
        )

    async with AsyncSessionLocal() as session:
        all_alpha = await retrieve_facts("proj_alpha", db=session)
        assert len(all_alpha) >= 2

        # Keyword filtered query
        glass_facts = await retrieve_facts("proj_alpha", query_terms=["glassmorphism"], db=session)
        assert len(glass_facts) == 1
        assert "glassmorphism" in glass_facts[0]["content"]

        # Fact type filtered query
        arch_facts = await retrieve_facts("proj_alpha", fact_type="architecture", db=session)
        assert len(arch_facts) == 1
        assert "SQLite" in arch_facts[0]["content"]


@pytest.mark.asyncio
async def test_no_cross_project_leakage():
    """Verify strict tenant and project isolation: facts for project A never leak to project B."""
    await init_db()

    async with AsyncSessionLocal() as session:
        await store_fact(
            project_id="secret_project_A",
            source="user",
            content="Top-secret banking API credentials and internal hostnames.",
            fact_type="credential",
            db=session,
        )

    async with AsyncSessionLocal() as session:
        # Querying from project B must return nothing
        leak_check = await retrieve_facts("public_project_B", query_terms=["banking"], db=session)
        assert len(leak_check) == 0, "Security violation: Cross-project fact leakage detected!"

        empty_b = await retrieve_facts("public_project_B", db=session)
        assert len(empty_b) == 0


@pytest.mark.asyncio
async def test_store_fact_validation():
    """Verify validation on required fields."""
    with pytest.raises(ValueError):
        await store_fact(project_id="", source="user", content="content")

    with pytest.raises(ValueError):
        await store_fact(project_id="proj", source="user", content="")

