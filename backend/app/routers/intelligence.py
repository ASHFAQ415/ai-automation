"""FastAPI routes for FALTU Superintelligence Core & FSE Benchmark."""
from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.dependencies import require_api_key
from app.services.intelligence.cognitive_core import CognitiveCore
from app.services.intelligence.fse_benchmark import FSEBenchmarkRunner
from app.services.intelligence.knowledge_store import KnowledgeStore
from app.services.intelligence.lesson_store import LessonStore
from app.services.intelligence.memory_store import MemoryStore
from app.services.intelligence.verifier import IndependentVerifier

logger = logging.getLogger("intelligence_router")

router = APIRouter(prefix="/api/intelligence", tags=["Intelligence"], dependencies=[Depends(require_api_key)])

_core = CognitiveCore()
_benchmark_runner = FSEBenchmarkRunner(_core)
_knowledge_store = KnowledgeStore()
_memory_store = MemoryStore()
_lesson_store = LessonStore()


class AnalyzeRequest(BaseModel):
    problem: str = Field(..., min_length=3, description="Problem statement or strategic requirement")
    context: dict[str, Any] = Field(default_factory=dict)


class PlanRequest(BaseModel):
    problem: str = Field(..., min_length=3, description="Problem statement or task to deliberate and plan")
    context: dict[str, Any] = Field(default_factory=dict)


class VerifyRequest(BaseModel):
    candidate_output: str | dict[str, Any] = Field(..., description="Proposed solution, code, or payload")
    context: dict[str, Any] = Field(default_factory=dict)
    min_confidence: float = Field(default=0.75, ge=0.0, le=1.0)


@router.post("/analyze")
async def analyze_problem(req: AnalyzeRequest):
    """Run meta-reasoning, problem clarification, and assumption checks."""
    try:
        res = _core.analyze(req.problem, req.context)
        return res.to_dict()
    except Exception as exc:
        logger.error("Analyze endpoint error: %s", exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.post("/plan")
async def deliberate_and_plan(req: PlanRequest):
    """Execute deliberate reasoning pipeline, plan formulation, and reasoning trace emission."""
    try:
        payload, trace = _core.deliberate_and_plan(req.problem, req.context)
        return {
            "result": payload,
            "trace": trace.to_dict(),
        }
    except Exception as exc:
        logger.error("Plan endpoint error: %s", exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.post("/verify")
async def verify_output(req: VerifyRequest):
    """Perform independent verification and challenge on a candidate output."""
    try:
        res = IndependentVerifier.verify(
            req.candidate_output,
            context=req.context,
            min_confidence=req.min_confidence,
        )
        return res.to_dict()
    except Exception as exc:
        logger.error("Verify endpoint error: %s", exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/benchmark")
async def get_fse_benchmark():
    """Execute standard FSE benchmark and return the 7-dimension Superintelligence Scorecard."""
    try:
        card = _benchmark_runner.run_benchmark()
        return card.to_dict()
    except Exception as exc:
        logger.error("Benchmark endpoint error: %s", exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get("/subsystems")
async def get_subsystems():
    """List the 8 Superintelligence Subsystems and their operational status."""
    return {
        "subsystems": [
            {"id": "cognitive_core", "name": "Cognitive Core", "status": "ACTIVE", "tier": "L1"},
            {"id": "meta_reasoner", "name": "Meta-Reasoning Engine", "status": "ACTIVE", "tier": "L1"},
            {"id": "knowledge_intel", "name": "Knowledge Intelligence", "status": "ACTIVE", "tier": "L1"},
            {"id": "memory_intel", "name": "Memory Intelligence", "status": "ACTIVE", "tier": "L1"},
            {"id": "world_model", "name": "World Model", "status": "SIMULATED", "tier": "L2"},
            {"id": "collective_intel", "name": "Collective Intelligence", "status": "ACTIVE", "tier": "L1"},
            {"id": "action_intel", "name": "Action Intelligence", "status": "ACTIVE", "tier": "L1"},
            {"id": "verifier", "name": "Verification Intelligence", "status": "ACTIVE", "tier": "L1"},
        ],
        "framework": "FALTU Superintelligence Framework (v3.0)",
    }


# ---------------------------------------------------------------------------
# KNOWLEDGE INTELLIGENCE ENDPOINTS
# ---------------------------------------------------------------------------

class AddFactRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    title: str = Field(..., min_length=3)
    content: str = Field(..., min_length=5)
    source: str = Field(default="operator")
    tags: list[str] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)

AddFactRequest.model_rebuild()


@router.get("/knowledge")
async def search_knowledge(
    q: str = "",
    topic: Optional[str] = None,
    min_confidence: float = 0.0,
    limit: int = 20,
):
    """Search structured knowledge repository."""
    results = _knowledge_store.search(
        query=q,
        topic=topic,
        min_confidence=min_confidence,
        limit=limit,
    )
    return {
        "count": len(results),
        "facts": [f.to_dict() for f in results],
        "stats": _knowledge_store.stats(),
    }


@router.post("/knowledge")
async def add_knowledge_fact(req: AddFactRequest):
    """Add a new atomic fact to the knowledge repository."""
    fact = _knowledge_store.add_fact(
        topic=req.topic,
        title=req.title,
        content=req.content,
        source=req.source,
        tags=req.tags,
        confidence=req.confidence,
        metadata=req.metadata,
    )
    return {"status": "created", "fact": fact.to_dict()}


# ---------------------------------------------------------------------------
# MEMORY INTELLIGENCE ENDPOINTS
# ---------------------------------------------------------------------------

class SetMemoryRequest(BaseModel):
    key: str = Field(..., min_length=1)
    value: Any = None
    category: str = Field(default="working")
    session_id: Optional[str] = None
    verified: bool = Field(default=False)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)

SetMemoryRequest.model_rebuild()


@router.get("/memory")
async def query_memory(
    category: Optional[str] = None,
    session_id: Optional[str] = None,
    verified_only: bool = False,
    limit: int = 50,
):
    """Query cognitive memory records."""
    items = _memory_store.query(
        category=category,
        session_id=session_id,
        verified_only=verified_only,
        limit=limit,
    )
    return {
        "count": len(items),
        "items": [item.to_dict() for item in items],
        "stats": _memory_store.stats(),
    }


@router.post("/memory")
async def store_memory(req: SetMemoryRequest):
    """Store or update a memory item with monotonic versioning."""
    item = _memory_store.set(
        key=req.key,
        value=req.value,
        category=req.category,
        session_id=req.session_id,
        verified=req.verified,
        confidence=req.confidence,
        metadata=req.metadata,
    )
    return {"status": "saved", "item": item.to_dict()}


# ---------------------------------------------------------------------------
# LESSON INTELLIGENCE ENDPOINTS
# ---------------------------------------------------------------------------

class RecordLessonRequest(BaseModel):
    title: str = Field(..., min_length=3)
    context_type: str = Field(..., min_length=2)
    scenario: str = Field(..., min_length=5)
    mistake_or_pattern: str = Field(..., min_length=5)
    prevention_or_playbook: str = Field(..., min_length=5)
    severity: str = Field(default="medium")
    status: str = Field(default="verified")
    metadata: dict[str, Any] = Field(default_factory=dict)

RecordLessonRequest.model_rebuild()


@router.get("/lessons")
async def find_lessons(
    context_type: Optional[str] = None,
    q: str = "",
    min_severity: Optional[str] = None,
    limit: int = 20,
):
    """Search lessons learned repository."""
    lessons = _lesson_store.find_lessons(
        context_type=context_type,
        query=q,
        min_severity=min_severity,
        limit=limit,
    )
    return {
        "count": len(lessons),
        "lessons": [lsn.to_dict() for lsn in lessons],
        "stats": _lesson_store.stats(),
    }


@router.post("/lessons")
async def record_lesson(req: RecordLessonRequest):
    """Record a new architectural or engineering lesson."""
    lesson = _lesson_store.record_lesson(
        title=req.title,
        context_type=req.context_type,
        scenario=req.scenario,
        mistake_or_pattern=req.mistake_or_pattern,
        prevention_or_playbook=req.prevention_or_playbook,
        severity=req.severity,
        status=req.status,
        metadata=req.metadata,
    )
    return {"status": "recorded", "lesson": lesson.to_dict()}


@router.post("/lessons/{lesson_id}/apply")
async def apply_lesson(lesson_id: str):
    """Increment application counter for a verified lesson."""
    ok = _lesson_store.apply_lesson(lesson_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    return {"status": "applied", "lesson_id": lesson_id}

