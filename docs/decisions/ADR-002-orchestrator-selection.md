# ADR-002: Orchestrator Engine Selection & Consolidation

**Date:** 2026-11-03 (Updated: 2026-11-04 Phase 8A Task 8)  
**Status:** Accepted  
**Deciders:** Mohd Ashfaq, Antigravity Architecture Team  
**Consulted:** [EXECUTION_PLAN.md](../EXECUTION_PLAN.md) — Step 4.1  

---

## 1. Context & Problem Statement

The repository previously contained three distinct workflow/DAG engines:
1. `backend/app/graph/engine.py` (`WorkflowGraphEngine`, `workflow_graph` singleton): 10-node deterministic graph managing lead deduplication, AI qualification, budget estimation, plan architecture, telegram approval gate, build generation, verification, and delivery.
2. `backend/app/graph/dag_engine.py`: A generic block-to-block topological sort engine with in-memory graph execution.
3. `backend/app/services/workflow_engine.py`: A legacy state transition validator and node ledger from earlier specifications.

Having multiple engines created ambiguity about which engine owns lead progression, state persistence, and error handling. Furthermore, canonical orchestrators had residual dependencies on deprecated modules.

---

## 2. Runtime Trace Audit

Runtime tracing of the active lead path:
- **Ingress entry point:** `backend/app/services/ingress_dispatcher.py` line 15:
  ```python
  from app.graph.engine import workflow_graph
  ...
  background_tasks.add_task(workflow_graph.run_pipeline_for_lead_bg, lead.id)
  ```
- **Approval gates:** `backend/app/routers/approvals.py` line 15:
  ```python
  from app.graph.engine import workflow_graph
  ...
  await workflow_graph.execute_build_subgraph(lead_id, db)
  ```
- **Topology inspection:** `backend/app/routers/graph.py` inspects the node definitions from `app.graph.engine`.

**Conclusion:** The live platform at runtime already relies exclusively on `backend/app/graph/engine.py`.

---

## 3. Decision Outcome

1. **Canonical Orchestrator:**
   - **`backend/app/graph/engine.py` (`WorkflowGraphEngine`)** is declared the **single canonical orchestrator** for all lead-to-cash pipeline progression and build subgraphs.
2. **BlockDAG Modularization (Phase 8A Task 8):**
   - `BlockDAG` and its supporting data models live in **`backend/app/graph/block_dag.py`**.
   - `backend/app/graph/engine.py` and `backend/app/graph/__init__.py` import directly from `block_dag.py`.
   - `backend/app/graph/dag_engine.py` is retained purely as a backward-compatible thin shim that emits a runtime `DeprecationWarning`. No production file under `backend/app` imports `dag_engine`.
   - `backend/app/services/workflow_engine.py` has zero production references across the application.
3. **Dot Swarm Orchestration Integration:**
   - Individual dot executions are governed by `backend/app/services/dot_service.py` (`run_dot`).
   - The state machine for dot runs persists states directly in the `dot_executions` table (`pending`, `running`, `completed`, `failed`, `timed_out`).

---

## 4. Consequences

### Positive
- One unambiguous orchestrator owns pipeline execution state.
- Zero risk of split-brain state between different workflow engines.
- `BlockDAG` lives cleanly in its own module without referencing deprecated modules.
- Clean path for Phase 5 guardrails and Phase 6 CI tests.

### Negative / Risks
- Legacy tests importing `dag_engine` receive a `DeprecationWarning` advising migration to `app.graph.block_dag`.
