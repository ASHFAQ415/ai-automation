"""Shared FastAPI dependencies — authentication, authorization, and guards.

C-1 Fix: Provides require_api_key dependency applied to all mutating/sensitive routes.
The API key is set via API_SECRET_KEY in hermes/.env or backend/.env.
"""
from __future__ import annotations

import logging
import secrets

from fastapi import Header, HTTPException, Request, status

from app.config import bypass_allowed, settings

logger = logging.getLogger("dependencies")


async def require_api_key(
    request: Request,
    x_api_key: str | None = Header(None)
) -> None:
    """Validate the X-Api-Key header against the configured API_SECRET_KEY.

    Usage:
        @router.post("/endpoint", dependencies=[Depends(require_api_key)])
        async def endpoint(...):
            ...

    Clients must include:
        X-Api-Key: <value of API_SECRET_KEY from hermes/.env>
    """
    if bypass_allowed():
        return

    if not settings.API_SECRET_KEY or settings.API_SECRET_KEY == "hermes-dev-key-change-me":
        logger.critical("Rejected protected request because API_SECRET_KEY is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server authentication is not configured.",
        )

    token = x_api_key
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:].strip()

    if token:
        if settings.API_SECRET_KEY and secrets.compare_digest(token, settings.API_SECRET_KEY):
            return
        if settings.FALTU_AGENT_API_KEY and secrets.compare_digest(token, settings.FALTU_AGENT_API_KEY):
            return

    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Api-Key header. Set X-Api-Key: <your API secret>.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    logger.warning("Rejected request with invalid API key (first 4 chars: %s...)", x_api_key[:4])
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid API key.",
        headers={"WWW-Authenticate": "ApiKey"},
    )


async def require_faltu_agent_api_key(
    x_faltu_agent_key: str | None = Header(None, alias="X-FALTU-Agent-Key"),
) -> None:
    """Authenticate the dedicated, read-only FALTU agent tool credential."""
    expected = settings.FALTU_AGENT_API_KEY
    if not expected:
        logger.error("Rejected FALTU agent tool request because FALTU_AGENT_API_KEY is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FALTU typed API tools are not configured.",
        )
    if x_faltu_agent_key and secrets.compare_digest(x_faltu_agent_key, expected):
        return

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing Hermes service credential.",
        headers={"WWW-Authenticate": "ApiKey"},
    )


async def require_dots_execution_enabled() -> None:
    """Verify DOTS_EXECUTION_ENABLED flag is turned on before executing dots."""
    if not getattr(settings, "DOTS_EXECUTION_ENABLED", False):
        logger.warning("Rejected dot execution because DOTS_EXECUTION_ENABLED is false")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="EXECUTION_DISABLED",
        )
