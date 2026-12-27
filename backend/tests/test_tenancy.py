"""Tests for Stage 10 — Multi-Tenant Isolation & Quota Management.

Covers:
- Plan resolution from API keys
- Quota comparison across subscription tiers (free < pro < enterprise)
- Daily task quota enforcement (QuotaExceededError)
- Strict cross-tenant query isolation
"""
from __future__ import annotations

import pytest

from app.services.tenancy import (
    QuotaExceededError,
    TenantContext,
    check_quota,
    filter_tasks_by_tenant,
    get_tenant,
)


def test_free_plan_has_lower_quota_than_pro():
    """Free plan quotas are strictly smaller than Pro plan quotas."""
    free = get_tenant("free_key_12345")
    pro = get_tenant("pro_key_98765")
    assert free.plan == "free"
    assert pro.plan == "pro"
    assert free.task_quota_daily < pro.task_quota_daily
    assert free.token_budget_daily < pro.token_budget_daily


def test_enterprise_plan_has_highest_quota():
    """Enterprise plan grants highest operational task limits."""
    ent = get_tenant("ent_key_corporation")
    pro = get_tenant("pro_key_agency")
    assert ent.plan == "enterprise"
    assert ent.task_quota_daily > pro.task_quota_daily


def test_quota_within_limit_passes():
    """Tasks executed below daily limit proceed without error."""
    tenant = get_tenant("free_key_sample")
    check_quota(tenant, current_daily_tasks=10)
    check_quota(tenant, current_daily_tasks=49)


def test_quota_exceeded_raises():
    """Attempting execution when daily task count meets or exceeds quota raises QuotaExceededError."""
    tenant = get_tenant("free_key_sample")
    with pytest.raises(QuotaExceededError, match="exceeded daily quota"):
        check_quota(tenant, current_daily_tasks=50)

    with pytest.raises(QuotaExceededError):
        check_quota(tenant, current_daily_tasks=51)


def test_tenant_isolation_in_task_query():
    """Tasks belonging to Tenant A are never returned to Tenant B."""
    tenant_a = TenantContext("tenant_A", "pro", 500, 5_000_000)
    tenant_b = TenantContext("tenant_B", "pro", 500, 5_000_000)

    mixed_tasks = [
        {"task_id": "t1", "tenant_id": "tenant_A", "data": "Alpha specs"},
        {"task_id": "t2", "tenant_id": "tenant_B", "data": "Beta secret"},
        {"task_id": "t3", "project_id": "tenant_A_proj1", "data": "Alpha roadmap"},
        {"task_id": "t4", "project_id": "tenant_B_proj2", "data": "Beta payroll"},
    ]

    a_view = filter_tasks_by_tenant(mixed_tasks, tenant_a)
    b_view = filter_tasks_by_tenant(mixed_tasks, tenant_b)

    assert len(a_view) == 2
    assert {t["task_id"] for t in a_view} == {"t1", "t3"}
    assert not any("Beta" in t.get("data", "") for t in a_view)

    assert len(b_view) == 2
    assert {t["task_id"] for t in b_view} == {"t2", "t4"}
    assert not any("Alpha" in t.get("data", "") for t in b_view)

