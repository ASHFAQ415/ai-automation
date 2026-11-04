"""Observability API routes: Prometheus/JSON metrics, dot execution telemetry, and runtime error inspector.

Phase 3: Database-backed dot execution aggregates with windowing and latency percentiles.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import require_api_key
from app.models import DotExecution
from app.services.observability import errors, generate_prometheus_metrics, metrics

logger = logging.getLogger("observability_router")
router = APIRouter(prefix="/api", tags=["Observability"])


def _calculate_percentile(values: list[float], p: float) -> float:
    """Calculate the p-th percentile from an ascending sorted list of floats."""
    if not values:
        return 0.0
    k = (len(values) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(values) - 1)
    d = k - f
    return round(values[f] + d * (values[c] - values[f]), 2)


def _parse_window(window: str) -> datetime | None:
    """Parse time window string (e.g. '1h', '24h', '7d', 'all') into UTC cutoff datetime."""
    now = datetime.now(timezone.utc)
    w = window.strip().lower()
    if w == "all":
        return None
    try:
        if w.endswith("h"):
            hours = int(w[:-1])
            return now - timedelta(hours=hours)
        if w.endswith("d"):
            days = int(w[:-1])
            return now - timedelta(days=days)
        if w.endswith("m"):
            minutes = int(w[:-1])
            return now - timedelta(minutes=minutes)
    except ValueError:
        pass
    # Default fallback to 24 hours
    return now - timedelta(hours=24)


@router.get("/metrics", dependencies=[Depends(require_api_key)])
async def get_metrics() -> dict[str, Any]:
    """Retrieve runtime operational metrics, counters, and latency percentiles (JSON format)."""
    return metrics.get_summary()


@router.get("/metrics/prometheus", response_class=PlainTextResponse, dependencies=[Depends(require_api_key)])
async def get_prometheus_metrics() -> str:
    """Retrieve runtime metrics in standard Prometheus exposition format."""
    return generate_prometheus_metrics(metrics)


@router.post("/metrics/reset", dependencies=[Depends(require_api_key)])
async def reset_metrics() -> dict[str, str]:
    """Reset operational metrics. Requires API key. Action is audit-logged."""
    logger.warning(
        "[AUDIT] metrics/reset called at %s — all operational counters wiped.",
        datetime.now(timezone.utc).isoformat(),
    )
    metrics.reset()
    return {"status": "METRICS_RESET"}


@router.get("/observability/errors", dependencies=[Depends(require_api_key)])
async def get_recent_errors(limit: int = 50) -> dict[str, Any]:
    """Inspect recent unhandled exceptions captured by ErrorTracker."""
    records = errors.get_recent_errors(limit=limit)
    return {
        "count": len(records),
        "errors": records,
    }


@router.get("/observability/dots", dependencies=[Depends(require_api_key)])
async def get_dot_observability_metrics(
    window: str = Query(default="24h", description="Time window for telemetry: '1h', '24h', '7d', 'all'"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Return dot execution telemetry aggregates (count, error_rate, p50_ms, p95_ms) per dot (Phase 3)."""
    cutoff = _parse_window(window)
    query = select(DotExecution)
    if cutoff is not None:
        query = query.where(DotExecution.created_at >= cutoff)

    result = await db.execute(query)
    records = result.scalars().all()

    grouped: dict[str, list[DotExecution]] = {}
    for record in records:
        grouped.setdefault(record.dot_name, []).append(record)

    dots_summary: dict[str, dict[str, Any]] = {}
    for dot_name, dot_records in grouped.items():
        total_runs = len(dot_records)
        failed_runs = sum(1 for r in dot_records if r.status != "completed")
        error_rate = round(failed_runs / total_runs, 4) if total_runs > 0 else 0.0
        latencies = sorted(r.latency_ms for r in dot_records)

        dots_summary[dot_name] = {
            "count": total_runs,
            "failed_count": failed_runs,
            "error_rate": error_rate,
            "p50_ms": _calculate_percentile(latencies, 50.0),
            "p95_ms": _calculate_percentile(latencies, 95.0),
        }

    total_runs = len(records)
    if not records:
        from app.services.observability import metrics
        mem_counters = metrics.get_summary().get("counters", {})
        mem_total = 0
        for k, v in mem_counters.items():
            if k.startswith("dot_executions_total"):
                mem_total += int(v)
                m = re.search(r"dot_name=([a-zA-Z0-9_-]+)", k)
                if m:
                    dname = m.group(1)
                    if dname not in dots_summary:
                        dots_summary[dname] = {
                            "count": 0,
                            "failed_count": 0,
                            "error_rate": 0.0,
                            "p50_ms": 0.0,
                            "p95_ms": 0.0,
                        }
                    dots_summary[dname]["count"] += int(v)
                    if "status=error" in k:
                        dots_summary[dname]["failed_count"] += int(v)
        if mem_total > 0:
            total_runs = mem_total
            for d in dots_summary.values():
                if d["count"] > 0:
                    d["error_rate"] = round(d["failed_count"] / d["count"], 4)

    return {
        "count": total_runs,
        "window": window,
        "total_executions": total_runs,
        "dots": dots_summary,
        "metrics": dots_summary,
    }


@router.post("/observability/errors/clear", dependencies=[Depends(require_api_key)])
async def clear_recent_errors() -> dict[str, str]:
    """Clear captured runtime error log. Requires API key. Action is audit-logged."""
    logger.warning(
        "[AUDIT] observability/errors/clear called at %s — error ring buffer wiped.",
        datetime.now(timezone.utc).isoformat(),
    )
    errors.clear()
    return {"status": "ERRORS_CLEARED"}
