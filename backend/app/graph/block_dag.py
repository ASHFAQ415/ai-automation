"""Autonomous Block-to-Block DAG Execution Engine.

Implements Phase 5 of Master Specification:
- Typed Block-to-Block connections with Pydantic schema validation
- Topological dependency sorting and cycle detection
- True parallel branch execution via asyncio.gather for non-dependent tiers
- Durable NodeLedger integration with input hashing & status tracking
- State snapshotting and rewind/replay capabilities
"""
from __future__ import annotations

import asyncio
import copy
import inspect
import logging
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Type

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.blocks._base import Block, BlockRegistry
from app.services.workflow_engine import NodeLedger

logger = logging.getLogger("block_dag")


# ==============================================================================
# EXCEPTIONS
# ==============================================================================

class DAGValidationError(ValueError):
    """Raised when DAG graph topology or typed schemas fail validation."""
    pass


class DAGCycleError(DAGValidationError):
    """Raised when a cycle is detected in the DAG."""
    pass


class DAGExecutionError(RuntimeError):
    """Raised when a node in the DAG fails execution."""
    def __init__(self, node_id: str, message: str, original_error: Exception | None = None):
        super().__init__(f"DAG node '{node_id}' failed: {message}")
        self.node_id = node_id
        self.original_error = original_error


# ==============================================================================
# DATA MODELS
# ==============================================================================

@dataclass
class DAGEdge:
    """Directed connection from a source node to a target node."""
    source: str
    target: str
    mapping: dict[str, str] = field(default_factory=dict)
    condition: Callable[[dict[str, Any]], bool] | None = None
    description: str = ""


@dataclass
class DAGNode:
    """An executable node in the DAG wrapping a Block or coroutine handler."""
    id: str
    block: Block | None = None
    handler: Callable[[dict[str, Any], Any], Coroutine[Any, Any, dict[str, Any]]] | None = None
    input_schema: Type[BaseModel] | None = None
    output_schema: Type[BaseModel] | None = None
    default_inputs: dict[str, Any] = field(default_factory=dict)
    description: str = ""

    def get_input_field_names(self) -> set[str]:
        if self.input_schema and hasattr(self.input_schema, "model_fields"):
            return set(self.input_schema.model_fields.keys())
        return set()

    def get_output_field_names(self) -> set[str]:
        if self.output_schema and hasattr(self.output_schema, "model_fields"):
            return set(self.output_schema.model_fields.keys())
        return set()


@dataclass
class DAGExecutionResult:
    """Complete execution record of a DAG run."""
    dag_id: str
    status: str                                  # "COMPLETED", "FAILED", "PARTIAL"
    node_results: dict[str, dict[str, Any]]      # node_id -> output dict
    execution_order: list[list[str]]             # parallel tiers executed
    snapshots: dict[str, dict[str, Any]]         # node_id -> cumulative state snapshot
    errors: dict[str, str] = field(default_factory=dict)
    duration_ms: float = 0.0

    @property
    def final_output(self) -> dict[str, Any]:
        """Return the output of the terminal node(s) or cumulative outputs."""
        merged: dict[str, Any] = {}
        for out in self.node_results.values():
            if isinstance(out, dict):
                merged.update(out)
        return merged


# ==============================================================================
# BLOCK DAG ENGINE
# ==============================================================================

class BlockDAG:
    """Directed Acyclic Graph orchestrator for typed Block and agent executions."""

    def __init__(self, dag_id: str = "default_dag", name: str = "Block DAG"):
        self.dag_id = dag_id
        self.name = name
        self.nodes: dict[str, DAGNode] = {}
        self.edges: list[DAGEdge] = []

    def add_node(
        self,
        node_id: str,
        block: Block | str | None = None,
        handler: Callable[[dict[str, Any], Any], Coroutine[Any, Any, dict[str, Any]]] | None = None,
        default_inputs: dict[str, Any] | None = None,
        description: str = "",
        input_schema: Type[BaseModel] | None = None,
        output_schema: Type[BaseModel] | None = None,
    ) -> BlockDAG:
        """Add a node to the DAG wrapping either a Block instance/id or a coroutine."""
        if node_id in self.nodes:
            raise DAGValidationError(f"Node '{node_id}' already exists in DAG '{self.dag_id}'")

        resolved_block: Block | None = None
        if isinstance(block, str):
            resolved_block = BlockRegistry.get(block)
            if not resolved_block:
                raise DAGValidationError(f"Block '{block}' not found in BlockRegistry")
        elif isinstance(block, Block):
            resolved_block = block

        in_schema = input_schema or (resolved_block.input_schema if resolved_block else None)
        out_schema = output_schema or (resolved_block.output_schema if resolved_block else None)

        self.nodes[node_id] = DAGNode(
            id=node_id,
            block=resolved_block,
            handler=handler,
            input_schema=in_schema,
            output_schema=out_schema,
            default_inputs=default_inputs or {},
            description=description or (resolved_block.description if resolved_block else ""),
        )
        return self

    def add_edge(
        self,
        source: str,
        target: str,
        mapping: dict[str, str] | None = None,
        condition: Callable[[dict[str, Any]], bool] | None = None,
        description: str = "",
    ) -> BlockDAG:
        """Add a directed edge connecting source node output to target node input."""
        self.edges.append(DAGEdge(
            source=source,
            target=target,
            mapping=mapping or {},
            condition=condition,
            description=description,
        ))
        return self

    def validate(self) -> None:
        """Perform static validation: node existence, cycle detection, and typed schema checks."""
        # 1. Node existence
        for edge in self.edges:
            if edge.source not in self.nodes:
                raise DAGValidationError(f"Edge references nonexistent source node: '{edge.source}'")
            if edge.target not in self.nodes:
                raise DAGValidationError(f"Edge references nonexistent target node: '{edge.target}'")

        # 2. Cycle Detection via Kahn's Algorithm
        adj: dict[str, list[str]] = defaultdict(list)
        in_degree: dict[str, int] = {n: 0 for n in self.nodes}

        for edge in self.edges:
            adj[edge.source].append(edge.target)
            in_degree[edge.target] += 1

        queue = deque([n for n, deg in in_degree.items() if deg == 0])
        visited_count = 0

        while queue:
            curr = queue.popleft()
            visited_count += 1
            for neighbor in adj[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if visited_count < len(self.nodes):
            raise DAGCycleError(f"Cycle detected in DAG '{self.dag_id}'. Graph must be acyclic.")

        # 3. Typed Edge Schema Compatibility Validation
        for edge in self.edges:
            src_node = self.nodes[edge.source]
            tgt_node = self.nodes[edge.target]

            if src_node.output_schema and tgt_node.input_schema:
                src_fields = src_node.get_output_field_names()
                tgt_fields = tgt_node.get_input_field_names()

                # If explicit mapping provided, ensure fields exist on source and target
                for src_field, tgt_field in edge.mapping.items():
                    if src_fields and src_field not in src_fields:
                        raise DAGValidationError(
                            f"Schema mismatch on edge {edge.source} -> {edge.target}: "
                            f"Source output schema '{src_node.output_schema.__name__}' has no field '{src_field}'"
                        )
                    if tgt_fields and tgt_field not in tgt_fields:
                        raise DAGValidationError(
                            f"Schema mismatch on edge {edge.source} -> {edge.target}: "
                            f"Target input schema '{tgt_node.input_schema.__name__}' has no field '{tgt_field}'"
                        )

    def get_execution_tiers(self) -> list[list[DAGNode]]:
        """Group nodes into topological levels (tiers) for parallel execution.

        Nodes in the same tier have no dependencies on each other and can execute concurrently.
        """
        self.validate()

        adj: dict[str, list[str]] = defaultdict(list)
        in_degree: dict[str, int] = {n: 0 for n in self.nodes}

        for edge in self.edges:
            adj[edge.source].append(edge.target)
            in_degree[edge.target] += 1

        current_tier = [n for n, deg in in_degree.items() if deg == 0]
        tiers: list[list[DAGNode]] = []

        while current_tier:
            tiers.append([self.nodes[nid] for nid in current_tier])
            next_tier = []
            for nid in current_tier:
                for neighbor in adj[nid]:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        next_tier.append(neighbor)
            current_tier = next_tier

        return tiers

    async def execute(
        self,
        initial_inputs: dict[str, Any] | None = None,
        db: AsyncSession | None = None,
        lead_id: int | None = None,
        stop_on_error: bool = True,
    ) -> DAGExecutionResult:
        """Execute the DAG tier-by-tier with true concurrent parallel branch execution."""
        start_time = time.time()
        self.validate()

        tiers = self.get_execution_tiers()
        node_results: dict[str, dict[str, Any]] = {}
        snapshots: dict[str, dict[str, Any]] = {}
        errors: dict[str, str] = {}
        execution_order: list[list[str]] = []
        cumulative_state: dict[str, Any] = copy.deepcopy(initial_inputs or {})

        overall_status = "COMPLETED"

        for tier in tiers:
            tier_node_ids = [n.id for n in tier]
            execution_order.append(tier_node_ids)

            # Filter nodes whose conditional edges are not satisfied
            nodes_to_run: list[DAGNode] = []
            for node in tier:
                # Check incoming edges
                incoming = [e for e in self.edges if e.target == node.id]
                should_run = True
                for edge in incoming:
                    if edge.condition:
                        src_out = node_results.get(edge.source, {})
                        if not edge.condition(src_out):
                            should_run = False
                            break
                if should_run:
                    nodes_to_run.append(node)
                else:
                    logger.info("Skipping node '%s' because edge condition was not met", node.id)
                    node_results[node.id] = {"skipped": True}

            if not nodes_to_run:
                continue

            # Run all nodes in the current tier IN PARALLEL
            tasks = [
                self._execute_single_node(
                    node=node,
                    node_results=node_results,
                    cumulative_state=cumulative_state,
                    db=db,
                    lead_id=lead_id,
                )
                for node in nodes_to_run
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

            tier_failed = False
            for node, res in zip(nodes_to_run, results):
                if isinstance(res, Exception):
                    err_msg = str(res)
                    errors[node.id] = err_msg
                    overall_status = "FAILED"
                    tier_failed = True
                    logger.error("DAG node '%s' failed: %s", node.id, err_msg)
                else:
                    node_results[node.id] = res
                    cumulative_state.update(res)
                    snapshots[node.id] = copy.deepcopy(cumulative_state)

            if tier_failed and stop_on_error:
                break

        duration = (time.time() - start_time) * 1000

        return DAGExecutionResult(
            dag_id=self.dag_id,
            status=overall_status,
            node_results=node_results,
            execution_order=execution_order,
            snapshots=snapshots,
            errors=errors,
            duration_ms=round(duration, 2),
        )

    async def _execute_single_node(
        self,
        node: DAGNode,
        node_results: dict[str, dict[str, Any]],
        cumulative_state: dict[str, Any],
        db: AsyncSession | None,
        lead_id: int | None,
    ) -> dict[str, Any]:
        """Assemble inputs from upstream edges and execute a single node."""
        # 1. Assemble inputs
        assembled_inputs = dict(node.default_inputs)

        # Apply incoming edge mappings
        incoming_edges = [e for e in self.edges if e.target == node.id]
        if incoming_edges:
            for edge in incoming_edges:
                src_out = node_results.get(edge.source, {})
                if edge.mapping:
                    for src_field, tgt_field in edge.mapping.items():
                        if src_field in src_out:
                            assembled_inputs[tgt_field] = src_out[src_field]
                else:
                    # Pass through matching fields
                    for k, v in src_out.items():
                        if node.input_schema and k in node.get_input_field_names():
                            assembled_inputs[k] = v
                        elif not node.input_schema:
                            assembled_inputs[k] = v
        else:
            # Root node: pass from initial cumulative_state
            if node.input_schema:
                for k in node.get_input_field_names():
                    if k in cumulative_state:
                        assembled_inputs[k] = cumulative_state[k]
            else:
                assembled_inputs.update(cumulative_state)

        # 2. NodeLedger check (if DB is provided)
        execution_record = None
        if db and lead_id:
            try:
                execution_record, is_cached = await NodeLedger.start_node(
                    db=db,
                    lead_id=lead_id,
                    node_id=node.id,
                    input_payload=assembled_inputs,
                )
                if is_cached and execution_record.output_data:
                    import json
                    logger.info("NodeLedger cached hit for node '%s'", node.id)
                    return json.loads(execution_record.output_data)
            except Exception as e:
                logger.warning("NodeLedger start failed for node '%s': %s", node.id, e)

        # 3. Execution
        output_data: dict[str, Any] = {}
        try:
            if node.block:
                # Instantiate typed Pydantic input
                if node.input_schema:
                    typed_in = node.input_schema(**assembled_inputs)
                else:
                    typed_in = assembled_inputs

                raw_output = await node.block.run(typed_in)

                if isinstance(raw_output, BaseModel):
                    output_data = raw_output.model_dump()
                elif isinstance(raw_output, dict):
                    output_data = raw_output
                else:
                    output_data = {"result": raw_output}

            elif node.handler:
                if inspect.iscoroutinefunction(node.handler):
                    output_data = await node.handler(assembled_inputs, db)
                else:
                    output_data = node.handler(assembled_inputs, db)

                if isinstance(output_data, BaseModel):
                    output_data = output_data.model_dump()
                elif not isinstance(output_data, dict):
                    output_data = {"result": output_data}
            else:
                output_data = {"echo": assembled_inputs}

            # 4. Finish in NodeLedger
            if db and execution_record:
                try:
                    await NodeLedger.finish_node(
                        db=db,
                        execution=execution_record,
                        output_payload=output_data,
                    )
                except Exception as e:
                    logger.warning("NodeLedger finish failed for node '%s': %s", node.id, e)

            return output_data

        except Exception as e:
            if db and execution_record:
                try:
                    await NodeLedger.finish_node(
                        db=db,
                        execution=execution_record,
                        error=str(e),
                    )
                except Exception:
                    pass
            raise DAGExecutionError(node.id, str(e), original_error=e)

    def rewind_to(self, result: DAGExecutionResult, target_node_id: str) -> dict[str, Any]:
        """Rollback state to the snapshot taken immediately after target_node_id executed."""
        if target_node_id not in result.snapshots:
            raise ValueError(f"No snapshot found for node '{target_node_id}' in execution result")
        return copy.deepcopy(result.snapshots[target_node_id])
