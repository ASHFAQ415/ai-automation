"""Tests for FALTU Superintelligence Phase 2: Knowledge, Memory & Lessons."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from main import app
from app.services.intelligence.knowledge_store import KnowledgeFact, KnowledgeStore
from app.services.intelligence.lesson_store import Lesson, LessonStore
from app.services.intelligence.memory_store import MemoryItem, MemoryStore


class TestKnowledgeStore:
    """Unit tests for KnowledgeStore."""

    def test_knowledge_store_seed_data_present(self) -> None:
        store = KnowledgeStore()
        assert store.count() >= 4
        stats = store.stats()
        assert stats["total_facts"] >= 4
        assert "architecture" in stats["topics"]
        assert stats["average_confidence"] > 0.9

    def test_add_and_get_fact(self) -> None:
        store = KnowledgeStore()
        fact = store.add_fact(
            topic="benchmarks",
            title="SWE-bench Lite Performance Target",
            content="Target 45%+ pass rate on SWE-bench lite using multi-agent verification loop.",
            source="FALTU Roadmap v3.0",
            tags=["swe_bench", "eval", "target"],
            confidence=0.95,
        )
        assert fact.id.startswith("fact_")
        retrieved = store.get_fact(fact.id)
        assert retrieved is not None
        assert retrieved.title == "SWE-bench Lite Performance Target"
        assert retrieved.confidence == 0.95
        assert "swe_bench" in retrieved.tags

    def test_search_facts_by_keyword_and_topic(self) -> None:
        store = KnowledgeStore()
        # Search for execution boundary
        results = store.search(query="execution boundary", topic="architecture")
        assert len(results) >= 1
        assert "run_dot" in results[0].content or "run_dot" in results[0].tags

    def test_update_fact_attributes(self) -> None:
        store = KnowledgeStore()
        fact = store.add_fact(
            topic="ops",
            title="Old Title",
            content="Old Content",
        )
        updated = store.update_fact(
            fact.id,
            title="New Title",
            content="New Content",
            confidence=0.88,
        )
        assert updated is not None
        assert updated.title == "New Title"
        assert updated.confidence == 0.88

    def test_delete_fact(self) -> None:
        store = KnowledgeStore()
        fact = store.add_fact(topic="temp", title="To Delete", content="Temporary")
        assert store.get_fact(fact.id) is not None
        assert store.delete_fact(fact.id) is True
        assert store.get_fact(fact.id) is None
        assert store.delete_fact("non_existent") is False


class TestMemoryStore:
    """Unit tests for MemoryStore."""

    def test_memory_set_and_get(self) -> None:
        store = MemoryStore()
        item = store.set(key="user_intent", value="build_fintech_dashboard", session_id="sess_01")
        assert item.key == "user_intent"
        assert item.version == 1

        retrieved = store.get(key="user_intent", session_id="sess_01")
        assert retrieved is not None
        assert retrieved.value == "build_fintech_dashboard"

    def test_memory_version_increments_on_update(self) -> None:
        store = MemoryStore()
        store.set(key="counter", value=1, session_id="sess_01")
        item2 = store.set(key="counter", value=2, session_id="sess_01")
        assert item2.version == 2
        assert item2.value == 2

    def test_memory_query_by_category_and_session(self) -> None:
        store = MemoryStore()
        store.set(key="k1", value="v1", category="working", session_id="s1")
        store.set(key="k2", value="v2", category="episodic", session_id="s1")
        store.set(key="k3", value="v3", category="working", session_id="s2")

        working_s1 = store.query(category="working", session_id="s1")
        assert len(working_s1) == 1
        assert working_s1[0].key == "k1"

    def test_verify_memory_item(self) -> None:
        store = MemoryStore()
        item = store.set(key="hypothesis", value="root_cause_is_oom", category="speculative", verified=False)
        assert item.verified is False

        ok = store.verify(item.id, verified_by="test_runner")
        assert ok is True
        refetched = store.get("hypothesis")
        assert refetched.verified is True
        assert refetched.verified_by == "test_runner"

    def test_prune_speculative_memory(self) -> None:
        store = MemoryStore()
        store.set(key="unconfirmed_1", value="guess1", category="speculative", verified=False)
        store.set(key="unconfirmed_2", value="guess2", category="speculative", verified=False)
        store.set(key="confirmed_fact", value="truth", category="verified", verified=True)

        pruned = store.prune_speculative()
        assert pruned == 2
        assert store.get("unconfirmed_1") is None
        assert store.get("confirmed_fact") is not None


class TestLessonStore:
    """Unit tests for LessonStore."""

    def test_lesson_store_seeds_verified_lessons(self) -> None:
        store = LessonStore()
        stats = store.stats()
        assert stats["total_lessons"] >= 4
        assert stats["verified_lessons"] >= 4
        assert "architecture" in stats["contexts"]

    def test_record_and_find_lessons(self) -> None:
        store = LessonStore()
        lsn = store.record_lesson(
            title="Always Pin Pytest Asyncio Loop Scope",
            context_type="testing",
            scenario="Running async tests under Python 3.11 with pytest-asyncio strict mode.",
            mistake_or_pattern="Using asyncio.get_event_loop() when no loop is active in thread.",
            prevention_or_playbook="Use asyncio.run() or mark test with @pytest.mark.asyncio and await.",
            severity="medium",
        )
        assert lsn.id.startswith("lsn_")
        results = store.find_lessons(context_type="testing", query="asyncio")
        assert len(results) >= 1
        assert "asyncio" in results[0].prevention_or_playbook.lower()

    def test_apply_lesson_increments_count(self) -> None:
        store = LessonStore()
        lsn = store.record_lesson(
            title="Sample Lesson",
            context_type="dev",
            scenario="Test",
            mistake_or_pattern="Test",
            prevention_or_playbook="Test",
        )
        assert lsn.times_applied == 0
        store.apply_lesson(lsn.id)
        store.apply_lesson(lsn.id)
        assert store._lessons[lsn.id].times_applied == 2

    def test_deprecate_lesson(self) -> None:
        store = LessonStore()
        lsn = store.record_lesson(
            title="Legacy Trick",
            context_type="legacy",
            scenario="Old",
            mistake_or_pattern="Old",
            prevention_or_playbook="Old",
        )
        store.deprecate_lesson(lsn.id)
        assert store._lessons[lsn.id].status == "deprecated"
        # Should not show up in verified searches
        assert len(store.find_lessons(context_type="legacy", status="verified")) == 0


class TestIntelligenceRouterPhase2:
    """Integration API tests for Phase 2 Knowledge, Memory & Lessons endpoints."""

    @pytest.mark.asyncio
    async def test_knowledge_endpoints(self) -> None:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"X-Api-Key": "test-key-allowed"}

            # Search knowledge
            resp = await client.get("/api/intelligence/knowledge?q=run_dot", headers=headers)
            assert resp.status_code == 200
            data = resp.json()
            assert data["count"] >= 1
            assert "facts" in data

            # Add knowledge
            add_resp = await client.post(
                "/api/intelligence/knowledge",
                headers=headers,
                json={
                    "topic": "security",
                    "title": "HMAC Webhook Signatures",
                    "content": "Verify all incoming Telegram and WhatsApp webhook signatures before processing.",
                    "source": "SecurityAuditDot",
                    "tags": ["webhook", "hmac", "security"],
                    "confidence": 1.0,
                },
            )
            assert add_resp.status_code == 200
            assert add_resp.json()["status"] == "created"

    @pytest.mark.asyncio
    async def test_memory_endpoints(self) -> None:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"X-Api-Key": "test-key-allowed"}

            # Store memory
            set_resp = await client.post(
                "/api/intelligence/memory",
                headers=headers,
                json={
                    "key": "selected_theme",
                    "value": "dark_glassmorphic",
                    "category": "working",
                    "session_id": "test_session_123",
                    "verified": True,
                },
            )
            assert set_resp.status_code == 200
            assert set_resp.json()["status"] == "saved"

            # Query memory
            get_resp = await client.get(
                "/api/intelligence/memory?session_id=test_session_123",
                headers=headers,
            )
            assert get_resp.status_code == 200
            items = get_resp.json()["items"]
            assert any(item["key"] == "selected_theme" for item in items)

    @pytest.mark.asyncio
    async def test_lessons_endpoints(self) -> None:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"X-Api-Key": "test-key-allowed"}

            # Find lessons
            get_resp = await client.get("/api/intelligence/lessons?q=schema", headers=headers)
            assert get_resp.status_code == 200
            data = get_resp.json()
            assert data["count"] >= 1

            # Record lesson
            rec_resp = await client.post(
                "/api/intelligence/lessons",
                headers=headers,
                json={
                    "title": "Always Use Exact CSS Easing",
                    "context_type": "ui_craft",
                    "scenario": "Micro-animations in frontend dashboards.",
                    "mistake_or_pattern": "Using bouncy springs or ease-in-out everywhere.",
                    "prevention_or_playbook": "Use cubic-bezier(0.22, 1, 0.36, 1) consistently.",
                    "severity": "medium",
                    "status": "verified",
                },
            )
            assert rec_resp.status_code == 200
            lesson_id = rec_resp.json()["lesson"]["id"]

            # Apply lesson
            apply_resp = await client.post(
                f"/api/intelligence/lessons/{lesson_id}/apply",
                headers=headers,
            )
            assert apply_resp.status_code == 200
            assert apply_resp.json()["status"] == "applied"
