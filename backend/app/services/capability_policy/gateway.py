"""Capability policy gateway — deterministic enforcement outside of the LLM."""
from __future__ import annotations

import logging
from typing import Any

from app.services.agent_tasks.schemas import TaskRequest
from app.services.capability_policy.capabilities import (
    ApprovalRequiredError,
    Capability,
    CapabilityDeniedError,
)

logger = logging.getLogger("capability_policy.gateway")

# Capabilities that ALWAYS require a human cryptographic approval token
APPROVAL_REQUIRED: set[Capability] = {
    Capability.git_push,
    Capability.filesystem_delete,
    Capability.customer_msg_send,
    Capability.payment_create,
    Capability.payment_refund,
    Capability.deployment_production,
    Capability.secrets_read,
}


def check_capability(
    task: TaskRequest,
    capability: Capability,
    approval_token: str | None = None,
) -> None:
    """
    Deterministically check whether a task has permission to invoke a capability.

    Rules:
    1. The capability MUST be explicitly declared in task.allowed_capabilities.
    2. Prompt text or objectives CANNOT escalate or grant capabilities.
    3. If the capability is in APPROVAL_REQUIRED, a non-empty approval_token must be provided.
    4. Raises CapabilityDeniedError or ApprovalRequiredError on violation.
    """
    # Canonicalize declared capabilities
    declared = {c for c in task.allowed_capabilities if isinstance(c, str)}

    if capability.value not in declared:
        logger.warning(
            "Capability DENIED: Task %s attempted undeclared capability '%s'",
            task.task_id,
            capability.value,
        )
        raise CapabilityDeniedError(
            f"Task '{task.task_id}' has not been granted capability '{capability.value}'. "
            f"Allowed: {sorted(declared)}"
        )

    # Check approval token requirement
    if capability in APPROVAL_REQUIRED:
        if not approval_token or not approval_token.strip():
            logger.warning(
                "Approval REQUIRED: Task %s attempted high-risk capability '%s' without an approval token",
                task.task_id,
                capability.value,
            )
            raise ApprovalRequiredError(
                f"Capability '{capability.value}' is high-risk and strictly requires a signed approval token."
            )

    logger.debug("Capability GRANTED: Task %s -> %s", task.task_id, capability.value)

