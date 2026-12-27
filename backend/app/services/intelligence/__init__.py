"""FALTU Superintelligence Service Package — 8 Subsystems & FSE Framework."""
from app.services.intelligence.assumption_checker import AssumptionChecker, AssumptionReport
from app.services.intelligence.cognitive_core import CognitiveCore
from app.services.intelligence.fse_benchmark import FSEBenchmarkRunner, STANDARD_FSE_TASKS
from app.services.intelligence.fse_metrics import (
    FSEDimension,
    FSEDimensionScore,
    FSEScorecard,
    FSETask,
)
from app.services.intelligence.knowledge_store import KnowledgeFact, KnowledgeStore
from app.services.intelligence.lesson_store import Lesson, LessonStore
from app.services.intelligence.memory_store import MemoryItem, MemoryStore
from app.services.intelligence.meta_reasoner import MetaAnalysis, MetaReasoner
from app.services.intelligence.reasoning_traces import ReasoningStep, ReasoningTrace
from app.services.intelligence.verifier import IndependentVerifier, VerificationResult
from app.services.intelligence.swarm_orchestrator import (
    DotProfile,
    DotPipelineStep,
    SwarmPipeline,
    SwarmExecutionResult,
    SwarmOrchestrator,
    swarm_orchestrator,
    DOT_PROFILES,
)

__all__ = [
    "AssumptionChecker",
    "AssumptionReport",
    "CognitiveCore",
    "FSEBenchmarkRunner",
    "STANDARD_FSE_TASKS",
    "FSEDimension",
    "FSEDimensionScore",
    "FSEScorecard",
    "FSETask",
    "KnowledgeFact",
    "KnowledgeStore",
    "Lesson",
    "LessonStore",
    "MemoryItem",
    "MemoryStore",
    "MetaAnalysis",
    "MetaReasoner",
    "ReasoningStep",
    "ReasoningTrace",
    "IndependentVerifier",
    "VerificationResult",
    "DotProfile",
    "DotPipelineStep",
    "SwarmPipeline",
    "SwarmExecutionResult",
    "SwarmOrchestrator",
    "swarm_orchestrator",
    "DOT_PROFILES",
]

