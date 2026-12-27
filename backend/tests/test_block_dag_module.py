"""Tests for BlockDAG module independence and execution order (Task 8 & Gate S6).

Validates:
1. Importing app.graph does NOT load the deprecated app.graph.dag_engine module.
2. A small BlockDAG executes nodes strictly in topological dependency order.
3. Importing app.graph.dag_engine emits a DeprecationWarning.
"""
from __future__ import annotations

import sys
import pytest

from app.graph.block_dag import BlockDAG


def test_importing_graph_does_not_load_dag_engine():
    """Ensure app.graph does not import the deprecated dag_engine module."""
    # Purge cached graph modules from sys.modules
    for mod_name in list(sys.modules.keys()):
        if mod_name.startswith("app.graph"):
            del sys.modules[mod_name]

    import app.graph

    assert "app.graph.dag_engine" not in sys.modules, (
        "Importing app.graph should not pull in app.graph.dag_engine"
    )
    assert hasattr(app.graph, "BlockDAG")


def test_dag_engine_emits_deprecation_warning():
    """Importing the shim app.graph.dag_engine emits DeprecationWarning."""
    # Purge from sys.modules so import triggers warning
    if "app.graph.dag_engine" in sys.modules:
        del sys.modules["app.graph.dag_engine"]

    with pytest.deprecated_call():
        import app.graph.dag_engine  # noqa: F401


@pytest.mark.asyncio
async def test_block_dag_executes_in_dependency_order():
    """Ensure nodes in a small BlockDAG execute strictly in topological order."""
    dag = BlockDAG(dag_id="test_order_dag", name="Order DAG")
    execution_trace: list[str] = []

    async def step_a(inputs: dict, context: dict) -> dict:
        execution_trace.append("A")
        return {"val_a": 10}

    async def step_b(inputs: dict, context: dict) -> dict:
        execution_trace.append("B")
        return {"val_b": inputs.get("from_a", 0) * 2}

    async def step_c(inputs: dict, context: dict) -> dict:
        execution_trace.append("C")
        return {"val_c": inputs.get("from_b", 0) + 5}

    dag.add_node("node_a", handler=step_a)
    dag.add_node("node_b", handler=step_b)
    dag.add_node("node_c", handler=step_c)

    dag.add_edge("node_a", "node_b", mapping={"val_a": "from_a"})
    dag.add_edge("node_b", "node_c", mapping={"val_b": "from_b"})

    result = await dag.execute()

    assert result.status == "COMPLETED"
    assert execution_trace == ["A", "B", "C"], f"Expected ['A', 'B', 'C'], got {execution_trace}"
    assert result.node_results["node_c"]["val_c"] == 25

