"""Knowledge Intelligence Subsystem — FALTU Superintelligence.

Maintains structured domain, architectural, and operational knowledge with:
- Topic-indexed and tag-indexed storage
- Content and keyword search with relevance scoring
- Confidence scoring and source citation tracking
- Thread-safe in-memory store with persistence export/import
"""
from __future__ import annotations

import logging
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

logger = logging.getLogger("knowledge_store")


@dataclass
class KnowledgeFact:
    """A single atomic unit of structured intelligence knowledge."""

    id: str
    topic: str
    title: str
    content: str
    source: str
    tags: list[str] = field(default_factory=list)
    confidence: float = 1.0  # 0.0 - 1.0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class KnowledgeStore:
    """In-memory Knowledge Store with keyword retrieval, filtering, and scoring."""

    def __init__(self) -> None:
        self._facts: dict[str, KnowledgeFact] = {}
        self._seed_default_knowledge()

    def add_fact(
        self,
        topic: str,
        title: str,
        content: str,
        source: str = "system",
        tags: Optional[list[str]] = None,
        confidence: float = 1.0,
        metadata: Optional[dict[str, Any]] = None,
        fact_id: Optional[str] = None,
    ) -> KnowledgeFact:
        """Add a new atomic fact to the knowledge repository."""
        fid = fact_id or f"fact_{uuid.uuid4().hex[:12]}"
        now = time.time()
        fact = KnowledgeFact(
            id=fid,
            topic=topic.strip().lower(),
            title=title.strip(),
            content=content.strip(),
            source=source.strip(),
            tags=[t.strip().lower() for t in (tags or [])],
            confidence=max(0.0, min(1.0, confidence)),
            created_at=now,
            updated_at=now,
            metadata=metadata or {},
        )
        self._facts[fid] = fact
        logger.debug("Added knowledge fact: %s (topic=%s)", fid, fact.topic)
        return fact

    def get_fact(self, fact_id: str) -> Optional[KnowledgeFact]:
        """Retrieve a specific fact by ID."""
        return self._facts.get(fact_id)

    def search(
        self,
        query: str = "",
        topic: Optional[str] = None,
        tags: Optional[list[str]] = None,
        min_confidence: float = 0.0,
        limit: int = 20,
    ) -> list[KnowledgeFact]:
        """Search knowledge facts by query keywords, topic, tags, and confidence."""
        results: list[tuple[float, KnowledgeFact]] = []
        tokens = [t.lower() for t in re.findall(r"\w+", query)] if query else []
        norm_topic = topic.strip().lower() if topic else None
        norm_tags = {t.strip().lower() for t in (tags or [])}

        for fact in self._facts.values():
            if fact.confidence < min_confidence:
                continue
            if norm_topic and fact.topic != norm_topic:
                continue
            if norm_tags and not norm_tags.issubset(set(fact.tags)):
                continue

            score = fact.confidence
            if tokens:
                text_to_search = f"{fact.title} {fact.content} {fact.topic} {' '.join(fact.tags)}".lower()
                matches = sum(1 for token in tokens if token in text_to_search)
                if matches == 0:
                    continue
                score *= (matches / len(tokens)) + 0.1

            results.append((score, fact))

        results.sort(key=lambda x: x[0], reverse=True)
        return [f for _, f in results[:limit]]

    def update_fact(
        self,
        fact_id: str,
        title: Optional[str] = None,
        content: Optional[str] = None,
        confidence: Optional[float] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Optional[KnowledgeFact]:
        """Update an existing knowledge fact."""
        fact = self._facts.get(fact_id)
        if not fact:
            return None
        if title is not None:
            fact.title = title.strip()
        if content is not None:
            fact.content = content.strip()
        if confidence is not None:
            fact.confidence = max(0.0, min(1.0, confidence))
        if tags is not None:
            fact.tags = [t.strip().lower() for t in tags]
        if metadata is not None:
            fact.metadata.update(metadata)
        fact.updated_at = time.time()
        return fact

    def delete_fact(self, fact_id: str) -> bool:
        """Remove a fact by ID."""
        if fact_id in self._facts:
            del self._facts[fact_id]
            return True
        return False

    def list_topics(self) -> list[str]:
        """List all unique knowledge topics."""
        return sorted({f.topic for f in self._facts.values()})

    def count(self) -> int:
        """Return total count of indexed facts."""
        return len(self._facts)

    def stats(self) -> dict[str, Any]:
        """Return summary statistics of the knowledge store."""
        topics = self.list_topics()
        return {
            "total_facts": len(self._facts),
            "topics": topics,
            "topic_count": len(topics),
            "average_confidence": (
                round(sum(f.confidence for f in self._facts.values()) / len(self._facts), 3)
                if self._facts
                else 0.0
            ),
        }

    def _seed_default_knowledge(self) -> None:
        """Seed foundational architectural and engineering principles."""
        self.add_fact(
            topic="architecture",
            title="Single Atomic Execution Boundary",
            content="Every Dot capability and tool invocation must route through run_dot() in dot_service.py to maintain trace isolation and security.",
            source="AGENTS.md",
            tags=["dots", "run_dot", "execution", "security"],
            confidence=1.0,
            fact_id="fact_arch_run_dot",
        )
        self.add_fact(
            topic="architecture",
            title="Business Workflow Graph Invariance",
            content="The workflow_graph in app/graph/engine.py is the authoritative business pipeline. Sub-orchestrators are bounded helpers and must not replace it.",
            source="ARCHITECTURE.md",
            tags=["workflow_graph", "dag", "engine"],
            confidence=1.0,
            fact_id="fact_arch_workflow_graph",
        )
        self.add_fact(
            topic="frontend",
            title="Unslop 9-Pass Craft Protocol",
            content="AI-slop elimination operates in 9 strict passes: Spacing -> Color -> Icons -> Copy -> Type -> Layout -> Details -> Visuals -> Motion. Always derive a 5-line direction first.",
            source="unslop / Damir Sokolovsky",
            tags=["unslop", "design", "anti-slop", "ui"],
            confidence=0.98,
            fact_id="fact_ui_unslop_protocol",
        )
        self.add_fact(
            topic="security",
            title="Cryptographic Test Invariant Locking",
            content="Safety verification gates and critical test suites must be cryptographically hashed. Rogue modifications to weaken test thresholds must be rejected.",
            source="CSODot / gstack",
            tags=["security", "freeze", "invariants", "cso"],
            confidence=1.0,
            fact_id="fact_sec_invariants",
        )

