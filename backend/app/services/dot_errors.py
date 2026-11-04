"""Canonical error definitions for specialist dot execution."""
from __future__ import annotations

from typing import Any


class DotError(Exception):
    """Base exception for all dot execution failures."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "PROVIDER_ERROR",
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.dot_name = dot_name
        self.request_id = request_id or ""
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "dot_name": self.dot_name,
            "request_id": self.request_id,
            "details": self.details,
        }


class DotNotFoundError(DotError):
    """Raised when a dot name is not found in the registry."""

    def __init__(
        self,
        message: str,
        *,
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code="DOT_NOT_FOUND",
            dot_name=dot_name,
            request_id=request_id,
            details=details,
        )


class DotValidationError(DotError):
    """Raised when prompt, parameters, or dot identifiers fail validation."""

    def __init__(
        self,
        message: str,
        *,
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code="VALIDATION_ERROR",
            dot_name=dot_name,
            request_id=request_id,
            details=details,
        )


class DotProviderError(DotError):
    """Raised when an underlying LLM provider or execution block fails."""

    def __init__(
        self,
        message: str,
        *,
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code="PROVIDER_ERROR",
            dot_name=dot_name,
            request_id=request_id,
            details=details,
        )


class DotTimeoutError(DotError):
    """Raised when a dot execution exceeds its timeout deadline."""

    def __init__(
        self,
        message: str = "Dot execution timed out",
        *,
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code="TIMEOUT",
            dot_name=dot_name,
            request_id=request_id,
            details=details,
        )


class DotExecutionDisabledError(DotError):
    """Raised when dot execution is disabled via DOTS_EXECUTION_ENABLED flag."""

    def __init__(
        self,
        message: str = "Dot execution is disabled by server configuration.",
        *,
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code="EXECUTION_DISABLED",
            dot_name=dot_name,
            request_id=request_id,
            details=details,
        )


class DotApprovalRequiredError(DotError):
    """Raised when a mutating or write-capable dot has not received required approval."""

    def __init__(
        self,
        message: str = "Write-capable dot execution requires prior approval.",
        *,
        dot_name: str = "",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code="APPROVAL_REQUIRED",
            dot_name=dot_name,
            request_id=request_id,
            details=details,
        )

