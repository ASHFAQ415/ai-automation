"""Tests for Stage 4 — Evaluation and Regression Harness.

Covers:
- Seed tasks inventory and completeness
- Acceptance criteria presence
- Agent registration checks
- EvalTask execution and result aggregation
- Baseline persistence and loading
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock
import pytest

from app.database import AsyncSessionLocal, init_db
from app.services.dots_engine import DOTS
from app.services.evaluation.harness import (
    DEFAULT_BASELINE_PATH,
    EvalResult,
    evaluate_task,
    load_baseline,
    run_eval_suite,
    write_baseline,
)
from app.services.evaluation.seed_tasks import SEED_TASKS, EvalTask


def test_seed_tasks_count():
    """Assert exactly 20 seed tasks exist (5 across each of 4 tiers)."""
    assert len(SEED_TASKS) == 20


def test_seed_tasks_have_acceptance_criteria():
    """Every seed task must define at least one explicit acceptance criterion."""
    for task in SEED_TASKS:
        assert len(task.acceptance_criteria) >= 1, f"Task {task.task_id} missing acceptance criteria"


def test_seed_tasks_agent_ids_registered():
    """Every agent_id in the seed tasks must correspond to a registered Dot."""
    for task in SEED_TASKS:
        assert task.agent_id in DOTS, f"Agent '{task.agent_id}' in task {task.task_id} not in DOTS registry"


def test_regression_baseline_file_exists():
    """The committed baseline file must exist and contain 20 task results."""
    assert DEFAULT_BASELINE_PATH.exists(), f"Baseline file missing at {DEFAULT_BASELINE_PATH}"
    data = load_baseline(DEFAULT_BASELINE_PATH)
    assert len(data) == 20
    for record in data:
        assert "task_id" in record
        assert "success" in record
        assert "latency_ms" in record
        assert record["policy_violations"] == 0


@pytest.mark.asyncio
async def test_evaluate_task_execution(monkeypatch):
    """Test evaluation of a single task through the harness."""
    await init_db()

    mock_run = AsyncMock(return_value={
        "status": "completed",
        "provider": "mock",
        "model": "qwen3:4b",
        "output": "Lead qualified as bakery bot",
        "tokens_used": 180,
    })
    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run)

    task = SEED_TASKS[0]  # eval_q1
    async with AsyncSessionLocal() as session:
        result = await evaluate_task(task, session, variant="A")

    assert isinstance(result, EvalResult)
    assert result.task_id == "eval_q1"
    assert result.success is True
    assert result.first_pass is True
    assert result.policy_violations == 0
    assert result.cost_usd > 0


@pytest.mark.asyncio
async def test_run_eval_suite_batch(monkeypatch, tmp_path):
    """Test evaluating a slice of tasks and serializing a custom baseline."""
    await init_db()

    mock_run = AsyncMock(return_value={
        "status": "completed",
        "provider": "mock",
        "model": "qwen3:4b",
        "output": "Simulated task output",
        "tokens_used": 200,
    })
    monkeypatch.setattr("app.services.dot_service.run_dot", mock_run)

    subset = SEED_TASKS[:3]
    async with AsyncSessionLocal() as session:
        results = await run_eval_suite(subset, session)

    assert len(results) == 3
    for r in results:
        assert r.success is True

    custom_baseline = tmp_path / "custom_baseline.json"
    written_path = write_baseline(results, custom_baseline)
    assert written_path.exists()

    loaded = load_baseline(custom_baseline)
    assert len(loaded) == 3
    assert loaded[0]["task_id"] == subset[0].task_id

