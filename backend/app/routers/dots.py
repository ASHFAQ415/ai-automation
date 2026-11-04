"""Canonical dot registry and execution routes (Phase 2)."""
from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.config import settings
from app.dependencies import require_api_key, require_dots_execution_enabled
from app.schemas import (
    DotChatRequest,
    DotDispatchResponse,
    DotDispatchRequest,
    DotMetadata,
)
from app.services.dot_errors import (
    DotApprovalRequiredError,
    DotError,
    DotNotFoundError,
    DotProviderError,
    DotTimeoutError,
    DotValidationError,
)
from app.services.dot_service import run_dot
from app.services.dots_engine import DOTS

logger = logging.getLogger("dots_router")

router = APIRouter(prefix="/api/dots", tags=["Dots"])


class InMemoryRateLimiter:
    """In-memory sliding window rate limiter per key (Phase 5.6).
    Documented limitation: in-memory state applies per process (single-worker).
    """

    def __init__(self, max_requests: int = 20, window_seconds: float = 60.0):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.history: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        with self._lock:
            now = time.monotonic()
            cutoff = now - self.window_seconds
            valid = [t for t in self.history[key] if t > cutoff]
            if len(valid) >= self.max_requests:
                self.history[key] = valid
                return False
            valid.append(now)
            self.history[key] = valid
            return True

    def reset(self) -> None:
        with self._lock:
            self.history.clear()


dots_rate_limiter = InMemoryRateLimiter(
    max_requests=getattr(settings, "DOTS_RATE_LIMIT_PER_MINUTE", 20),
    window_seconds=60.0,
)



@router.get("", response_model=dict, dependencies=[Depends(require_api_key)])
async def list_dots() -> dict:
    """Return a canonical registry of every available specialist dot (authenticated)."""
    dots = []
    for key in sorted(DOTS):
        dot = DOTS[key]
        dots.append(
            DotMetadata(
                name=dot.name,
                title=dot.title,
                provider=dot.default_model_provider,
                preferred_model=dot.preferred_model,
                max_steps=dot.max_steps,
                block_ids=list(dot.block_ids),
                skills=list(dot.skills),
                route=f"/api/dots/{dot.name}",
                writes=dot.writes,
            ).model_dump(mode="json")
        )
    return {"count": len(dots), "dots": dots}


@router.get("/{dot_name}", response_model=DotMetadata, dependencies=[Depends(require_api_key)])
async def get_dot(dot_name: str) -> DotMetadata:
    """Return metadata for a single registered dot (authenticated)."""
    normalized = dot_name.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized not in DOTS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown dot '{dot_name}'. Available dots: {', '.join(sorted(DOTS.keys()))}",
        )

    dot = DOTS[normalized]
    return DotMetadata(
        name=dot.name,
        title=dot.title,
        provider=dot.default_model_provider,
        preferred_model=dot.preferred_model,
        max_steps=dot.max_steps,
        block_ids=list(dot.block_ids),
        skills=list(dot.skills),
        route=f"/api/dots/{dot.name}",
        writes=dot.writes,
    )


@router.post(
    "/dispatch",
    response_model=DotDispatchResponse,
    dependencies=[Depends(require_api_key), Depends(require_dots_execution_enabled)],
)
async def dispatch_dot(payload: DotDispatchRequest, request: Request) -> DotDispatchResponse:
    # Phase 5.6: In-memory per-key rate limiting
    client_key = request.headers.get("X-Api-Key") or (request.client.host if request.client else "unknown")
    if not dots_rate_limiter.is_allowed(client_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: maximum {dots_rate_limiter.max_requests} requests per minute",
        )
    """Execute a specialist dot with strict validation, feature flagging, and clear failure semantics."""
    normalized = payload.dot_name.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized not in DOTS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown dot '{payload.dot_name}'. Available dots: {', '.join(sorted(DOTS.keys()))}",
        )

    try:
        result = await run_dot(
            name=normalized,
            prompt=payload.user_message,
            session_id=payload.session_id,
            model_override=payload.model_override,
            dry_run=payload.dry_run,
            approval_id=payload.approval_id,
        )
    except DotNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=exc.message,
        ) from exc
    except DotValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.message,
        ) from exc
    except DotTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=exc.message,
        ) from exc
    except DotApprovalRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=exc.message,
        ) from exc
    except (DotProviderError, DotError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=exc.message,
        ) from exc

    return DotDispatchResponse(
        dot_name=result.dot_name,
        title=result.title,
        session_id=result.session_id,
        response=result.response,
        request_id=result.request_id,
    )


@router.post(
    "/{dot_name}/chat",
    response_model=DotDispatchResponse,
    dependencies=[Depends(require_api_key), Depends(require_dots_execution_enabled)],
)
async def chat_with_dot(dot_name: str, payload: DotChatRequest, request: Request) -> DotDispatchResponse:
    client_key = request.headers.get("X-Api-Key") or (request.client.host if request.client else "unknown")
    if not dots_rate_limiter.is_allowed(client_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: maximum {dots_rate_limiter.max_requests} requests per minute",
        )
    """Send a direct conversational task to a specific named dot."""
    normalized = dot_name.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized not in DOTS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown dot '{dot_name}'. Available dots: {', '.join(sorted(DOTS.keys()))}",
        )

    try:
        result = await run_dot(
            name=normalized,
            prompt=payload.message,
            session_id=payload.session_id,
            model_override=payload.model_override,
            dry_run=payload.dry_run,
            approval_id=payload.approval_id,
        )
    except DotNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=exc.message,
        ) from exc
    except DotValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.message,
        ) from exc
    except DotTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=exc.message,
        ) from exc
    except DotApprovalRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=exc.message,
        ) from exc
    except (DotProviderError, DotError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=exc.message,
        ) from exc

    return DotDispatchResponse(
        dot_name=result.dot_name,
        title=result.title,
        session_id=result.session_id,
        response=result.response,
        request_id=result.request_id,
    )
