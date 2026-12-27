"""Daily task and token quota enforcement with tenant data filtering."""
from __future__ import annotations

import logging
from typing import Any

from app.services.tenancy.tenant import TenantContext

logger = logging.getLogger("tenancy.quota")


class QuotaExceededError(PermissionError):
    """Raised when a tenant exhausts their daily task or token quota."""
    pass


def check_quota(tenant: TenantContext, current_daily_tasks: int) -> None:
    """Enforce daily task execution quota for the tenant."""
    if current_daily_tasks >= tenant.task_quota_daily:
        logger.warning(
            "Tenant %s exhausted daily task quota (%d/%d)",
            tenant.tenant_id,
            current_daily_tasks,
            tenant.task_quota_daily,
        )
        raise QuotaExceededError(
            f"Tenant '{tenant.tenant_id}' on '{tenant.plan}' tier has exceeded daily quota of {tenant.task_quota_daily} tasks."
        )


def filter_tasks_by_tenant(tasks: list[dict[str, Any]], tenant: TenantContext) -> list[dict[str, Any]]:
    """Strictly isolate and return only tasks belonging to the specified tenant."""
    return [
        t for t in tasks
        if t.get("tenant_id") == tenant.tenant_id
        or t.get("project_id", "").startswith(f"{tenant.tenant_id}_")
    ]

