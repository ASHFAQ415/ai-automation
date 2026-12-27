"""Tenant identity and plan contextualization."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TenantContext:
    tenant_id: str
    plan: str  # "free" | "pro" | "enterprise"
    task_quota_daily: int
    token_budget_daily: int


# Plan limits matrix
PLAN_LIMITS = {
    "free": {"task_quota": 50, "token_budget": 500_000},
    "pro": {"task_quota": 500, "token_budget": 5_000_000},
    "enterprise": {"task_quota": 10_000, "token_budget": 100_000_000},
}


def get_tenant(api_key: str) -> TenantContext:
    """Resolve tenant identity and subscription quotas from the API key."""
    key = (api_key or "").strip()
    if key.startswith("ent_") or "enterprise" in key:
        plan = "enterprise"
        tenant_id = "tenant_enterprise"
    elif key.startswith("pro_") or "pro" in key:
        plan = "pro"
        tenant_id = "tenant_pro"
    else:
        plan = "free"
        tenant_id = f"tenant_{key[:8]}" if key else "tenant_anonymous"

    limits = PLAN_LIMITS[plan]
    return TenantContext(
        tenant_id=tenant_id,
        plan=plan,
        task_quota_daily=limits["task_quota"],
        token_budget_daily=limits["token_budget"],
    )

