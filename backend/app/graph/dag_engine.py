"""Deprecated shim for BlockDAG.

DEPRECATED: See docs/decisions/ADR-002-orchestrator-selection.md.
Import from app.graph.block_dag instead.
"""
from __future__ import annotations

import warnings

warnings.warn(
    "app.graph.dag_engine is deprecated and will be removed; import from app.graph.block_dag instead",
    DeprecationWarning,
    stacklevel=2,
)

from app.graph.block_dag import (
    BlockDAG,
    DAGCycleError,
    DAGEdge,
    DAGExecutionError,
    DAGExecutionResult,
    DAGNode,
    DAGValidationError,
)

__all__ = [
    "BlockDAG",
    "DAGCycleError",
    "DAGEdge",
    "DAGExecutionError",
    "DAGExecutionResult",
    "DAGNode",
    "DAGValidationError",
]
