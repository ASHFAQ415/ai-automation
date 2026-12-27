"""Fine-grained capability declarations and security exceptions."""
from __future__ import annotations

from enum import Enum


class CapabilityDeniedError(PermissionError):
    """Raised when an agent or task attempts to use an undeclared capability."""
    pass


class ApprovalRequiredError(PermissionError):
    """Raised when a high-risk capability is invoked without a valid cryptographic approval token."""
    pass


class Capability(str, Enum):
    """Granular capability-based access control tokens."""

    # Repository & Version Control
    repository_read = "repository.read"
    repository_write = "repository.write"
    git_branch = "git.branch"
    git_commit = "git.commit"
    git_push = "git.push"

    # Filesystem
    filesystem_read = "filesystem.read"
    filesystem_write = "filesystem.write"
    filesystem_delete = "filesystem.delete"

    # Execution & Compute
    process_execute = "process.execute"
    container_execute = "container.execute"

    # Network & External APIs
    network_fetch = "network.fetch"
    network_post = "network.post"
    external_api_write = "external_api.write"

    # Customer Messaging
    customer_msg_draft = "customer_message.draft"
    customer_msg_send = "customer_message.send"

    # Billing & Financial
    payment_quote = "payment.quote"
    payment_create = "payment.create"
    payment_refund = "payment.refund"

    # Deployment
    deployment_preview = "deployment.preview"
    deployment_production = "deployment.production"

    # Secrets
    secrets_read = "secrets.read"

