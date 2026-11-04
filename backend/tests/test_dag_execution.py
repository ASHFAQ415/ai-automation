"""Verification Test Suite for Phase 5: BlockDAG Execution Engine.

Verifies:
- Acyclic topology and cycle detection (DAGCycleError)
- Static typed schema and edge validation (DAGValidationError)
- Parallel branch execution via topological tiering (asyncio.gather)
- Conditional edge branching and skipping
- Durable NodeLedger integration & execution tracking in SQLite
- State snapshotting & state rewind capabilities
- End-to-end integration with registered Blocks
"""
from __future__ import annotations

import asyncio
import time
from typing import Any
import pytest
from sqlalchemy import select

from app.blocks._base import Block, BlockCategory, BlockInput, BlockOutput, SideEffect
from app.database import AsyncSessionLocal, init_db
from app.graph.dag_engine import (
    BlockDAG,
    DAGCycleError,
    DAGValidationError,
)
from app.models import Lead, NodeExecution


# ==============================================================================
# TEST FIXTURES & MOCK BLOCKS
# ==============================================================================

class StepAInput(BlockInput):
    initial_value: int = 10


class StepAOutput(BlockOutput):
    score: int
    tag: str


class StepBInput(BlockInput):
    score: int


class StepBOutput(BlockOutput):
    doubled_score: int


class MockStepABlock(Block):
    id = "mock_step_a"
    name = "Mock Step A"
    description = "Outputs a score"
    category = BlockCategory.UTILITY
    input_schema = StepAInput
    output_schema = StepAOutput
    side_effect = SideEffect.READ

    async def run(self, input_data: StepAInput) -> StepAOutput:
        return StepAOutput(score=input_data.initial_value * 2, tag="PROCESSED")


class MockStepBBlock(Block):
    id = "mock_step_b"
    name = "Mock Step B"
    description = "Doubles the score"
    category = BlockCategory.UTILITY
    input_schema = StepBInput
    output_schema = StepBOutput
    side_effect = SideEffect.READ

    async def run(self, input_data: StepBInput) -> StepBOutput:
        return StepBOutput(doubled_score=input_data.score * 2)


# ==============================================================================
# TESTS
# ==============================================================================

def test_dag_cycle_detection():
    """Verify cycle detection identifies loops and raises DAGCycleError."""
    dag = BlockDAG(dag_id="cycle_test")
    dag.add_node("node_1")
    dag.add_node("node_2")
    dag.add_node("node_3")

    dag.add_edge("node_1", "node_2")
    dag.add_edge("node_2", "node_3")
    dag.add_edge("node_3", "node_1")  # Cycle!

    with pytest.raises(DAGCycleError) as exc_info:
        dag.validate()
    assert "Cycle detected" in str(exc_info.value)


def test_dag_typed_edge_validation():
    """Verify schema mismatches between block inputs and outputs are caught statically."""
    dag = BlockDAG(dag_id="schema_test")
    dag.add_node("a", block=MockStepABlock())
    dag.add_node("b", block=MockStepBBlock())

    # 1. Invalid source field
    dag.add_edge("a", "b", mapping={"non_existent_source_field": "score"})
    with pytest.raises(DAGValidationError) as exc:
        dag.validate()
    assert "has no field 'non_existent_source_field'" in str(exc.value)

    # 2. Invalid target field
    dag.edges.clear()
    dag.add_edge("a", "b", mapping={"score": "non_existent_target_field"})
    with pytest.raises(DAGValidationError) as exc:
        dag.validate()
    assert "has no field 'non_existent_target_field'" in str(exc.value)

    # 3. Valid mapping succeeds
    dag.edges.clear()
    dag.add_edge("a", "b", mapping={"score": "score"})
    dag.validate()  # Passes cleanly


@pytest.mark.asyncio
async def test_dag_parallel_branch_execution():
    """Verify independent parallel branches execute concurrently in the same tier."""
    dag = BlockDAG(dag_id="diamond_parallel_dag")

    # Tracking list to verify concurrent execution
    timestamps: dict[str, float] = {}

    async def sleep_handler_1(inputs: dict[str, Any], db):
        timestamps["b_start"] = time.time()
        await asyncio.sleep(0.1)
        timestamps["b_end"] = time.time()
        return {"b_val": 200}

    async def sleep_handler_2(inputs: dict[str, Any], db):
        timestamps["c_start"] = time.time()
        await asyncio.sleep(0.1)
        timestamps["c_end"] = time.time()
        return {"c_val": 300}

    async def agg_handler(inputs: dict[str, Any], db):
        return {"total": inputs.get("b_val", 0) + inputs.get("c_val", 0)}

    # Root -> [B, C in parallel] -> D (aggregate)
    dag.add_node("root", handler=lambda inp, db: {"seed": 100})
    dag.add_node("branch_b", handler=sleep_handler_1)
    dag.add_node("branch_c", handler=sleep_handler_2)
    dag.add_node("aggregator", handler=agg_handler)

    dag.add_edge("root", "branch_b")
    dag.add_edge("root", "branch_c")
    dag.add_edge("branch_b", "aggregator")
    dag.add_edge("branch_c", "aggregator")

    tiers = dag.get_execution_tiers()
    assert len(tiers) == 3
    assert [n.id for n in tiers[0]] == ["root"]
    assert sorted([n.id for n in tiers[1]]) == ["branch_b", "branch_c"]
    assert [n.id for n in tiers[2]] == ["aggregator"]

    t0 = time.time()
    result = await dag.execute()
    elapsed = time.time() - t0

    assert result.status == "COMPLETED"
    assert result.node_results["aggregator"]["total"] == 500

    # Since branch_b and branch_c ran in parallel, elapsed should be ~0.1s + overhead, NOT 0.2s+
    assert elapsed < 0.25
    # Verify execution overlap
    assert abs(timestamps["b_start"] - timestamps["c_start"]) < 0.05


@pytest.mark.asyncio
async def test_dag_conditional_edge_branching():
    """Verify conditional edges route or skip nodes based on upstream evaluation."""
    dag = BlockDAG(dag_id="conditional_dag")

    dag.add_node("qualify", handler=lambda inp, db: {"score": 85})
    dag.add_node("hot_deal_flow", handler=lambda inp, db: {"tier": "HOT_VIP"})
    dag.add_node("cold_nurture_flow", handler=lambda inp, db: {"tier": "COLD_NURTURE"})

    dag.add_edge("qualify", "hot_deal_flow", condition=lambda out: out.get("score", 0) >= 70)
    dag.add_edge("qualify", "cold_nurture_flow", condition=lambda out: out.get("score", 0) < 70)

    result = await dag.execute()
    assert result.status == "COMPLETED"
    assert result.node_results["hot_deal_flow"]["tier"] == "HOT_VIP"
    assert result.node_results["cold_nurture_flow"].get("skipped") is True


@pytest.mark.asyncio
async def test_dag_node_ledger_tracking_and_db():
    """Verify DAG node execution logs entries into NodeExecution table with input hashing."""
    await init_db()

    async with AsyncSessionLocal() as session:
        lead = Lead(name="DAG Test Lead", requirement="Build full DAG engine", status="NEW")
        session.add(lead)
        await session.commit()
        await session.refresh(lead)

        dag = BlockDAG(dag_id="db_dag")
        dag.add_node("step_a", block=MockStepABlock(), default_inputs={"initial_value": 25})
        dag.add_node("step_b", block=MockStepBBlock())
        dag.add_edge("step_a", "step_b", mapping={"score": "score"})

        result = await dag.execute(db=session, lead_id=lead.id)
        assert result.status == "COMPLETED"
        assert result.node_results["step_b"]["doubled_score"] == 100

        # Verify executions recorded in database
        executions_q = await session.execute(
            select(NodeExecution).where(NodeExecution.lead_id == lead.id)
        )
        records = executions_q.scalars().all()
        assert len(records) >= 2
        node_ids = {r.node_id for r in records}
        assert "step_a" in node_ids
        assert "step_b" in node_ids
        assert all(r.status == "COMPLETED" for r in records)


@pytest.mark.asyncio
async def test_dag_state_rewind():
    """Verify state rewind restores cumulative snapshot back to a prior node."""
    dag = BlockDAG(dag_id="rewind_dag")

    dag.add_node("step_1", handler=lambda inp, db: {"var1": "step1_data"})
    dag.add_node("step_2", handler=lambda inp, db: {"var2": "step2_data"})
    dag.add_node("step_3", handler=lambda inp, db: {"var3": "step3_data"})

    dag.add_edge("step_1", "step_2")
    dag.add_edge("step_2", "step_3")

    result = await dag.execute()
    assert result.status == "COMPLETED"

    # Cumulative final state has all three
    assert "var1" in result.final_output
    assert "var2" in result.final_output
    assert "var3" in result.final_output

    # Rewind to step_1
    snapshot_1 = dag.rewind_to(result, "step_1")
    assert snapshot_1.get("var1") == "step1_data"
    assert "var2" not in snapshot_1
    assert "var3" not in snapshot_1

    # Rewind to step_2
    snapshot_2 = dag.rewind_to(result, "step_2")
    assert snapshot_2.get("var1") == "step1_data"
    assert snapshot_2.get("var2") == "step2_data"
    assert "var3" not in snapshot_2


@pytest.mark.asyncio
async def test_workflow_engine_block_dag_integration():
    """Verify WorkflowGraphEngine exposes create_block_dag and executes real registered blocks."""
    from app.graph.engine import workflow_graph

    dag = workflow_graph.create_block_dag("engine_integration_dag")
    dag.add_node("telemetry", block="get_telemetry")
    dag.add_node("revenue", block="get_revenue_summary")

    # Run the two blocks in parallel
    result = await workflow_graph.execute_block_dag(dag)
    assert result.status == "COMPLETED"
    assert "total_leads" in result.node_results["telemetry"]
    assert "total_inr" in result.node_results["revenue"]
