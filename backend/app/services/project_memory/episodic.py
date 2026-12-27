"""Episodic and factual memory storage and retrieval for projects."""
from __future__ import annotations

import logging
from typing import Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.project_memory.models import AgentProjectFact

logger = logging.getLogger("project_memory.episodic")


async def store_fact(
    project_id: str,
    source: str,
    content: str,
    fact_type: str = "requirement",
    confidence: float = 1.0,
    db: AsyncSession | None = None,
) -> AgentProjectFact:
    """Persist a single provenance-tracked project fact."""
    if not project_id or not content:
        raise ValueError("project_id and content are required to store a fact")

    fact = AgentProjectFact(
        project_id=str(project_id),
        source=str(source),
        content=str(content),
        fact_type=str(fact_type),
        confidence=float(confidence),
    )
    if db is not None:
        db.add(fact)
        await db.flush()
        await db.commit()
    logger.info("Stored fact %s for project %s (%s)", fact.id, project_id, fact_type)
    return fact


async def retrieve_facts(
    project_id: str,
    query_terms: list[str] | None = None,
    fact_type: str | None = None,
    limit: int = 10,
    db: AsyncSession | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve project facts matching search terms.
    Strict project boundary: NEVER returns facts from other projects.
    """
    if db is None:
        return []

    stmt = select(AgentProjectFact).where(AgentProjectFact.project_id == str(project_id))

    if fact_type:
        stmt = stmt.where(AgentProjectFact.fact_type == str(fact_type))

    stmt = stmt.order_by(AgentProjectFact.created_at.desc()).limit(limit)
    result = await db.execute(stmt)
    rows = result.scalars().all()

    facts = [
        {
            "id": r.id,
            "project_id": r.project_id,
            "fact_type": r.fact_type,
            "content": r.content,
            "source": r.source,
            "confidence": r.confidence,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

    # If query_terms provided, filter in-memory for keyword containment
    if query_terms:
        lowered_terms = [t.lower() for t in query_terms if t]
        filtered = []
        for f in facts:
            content_lower = f["content"].lower()
            if any(term in content_lower for term in lowered_terms):
                filtered.append(f)
        return filtered

    return facts

