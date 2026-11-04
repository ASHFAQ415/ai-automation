"""Canonical dot execution service layer.



Phase 4 Orchestrator:

- State Machine: persists 'running' -> 'completed' / 'failed' / 'timed_out' in dot_executions

- Configurable timeout per call (defaults to 120.0s)

- Transient retry policy: exactly 1 retry for transient provider errors (timeout, 429, 5xx)

- Zero retries for validation, not-found, or authorization errors

"""

from __future__ import annotations



import asyncio

import logging

import uuid

from typing import Any, Awaitable, Callable



from app.services.dot_errors import (

    DotApprovalRequiredError,

    DotError,

    DotExecutionDisabledError,

    DotNotFoundError,

    DotProviderError,

    DotTimeoutError,

    DotValidationError,

)

from app.services.dots_engine import DOTS, execute_dot

from app.services.session_ids import InvalidSessionId, validate_session_id



logger = logging.getLogger("dot_service")



# Default timeout per Phase 4.3 specification (120 seconds)

DEFAULT_TIMEOUT_SECONDS: float = 120.0





class DotResult:

    """Execution result that unpacks as (title, response) while preserving metadata."""



    def __init__(

        self,

        title: str,

        response: str,

        request_id: str,

        session_id: str,

        dot_name: str,

    ) -> None:

        self.title = title

        self.response = response

        self.request_id = request_id

        self.session_id = session_id

        self.dot_name = dot_name



    def __iter__(self):

        yield self.title

        yield self.response



    def __getitem__(self, idx: int) -> str:

        if idx == 0:

            return self.title

        if idx == 1:

            return self.response

        raise IndexError("DotResult only supports index 0 (title) and 1 (response)")



    def __len__(self) -> int:

        return 2



    def __repr__(self) -> str:

        return (

            f"DotResult(title={self.title!r}, response={self.response[:40]!r}..., "

            f"request_id={self.request_id!r}, dot_name={self.dot_name!r})"

        )





def _normalize_name(name: str) -> str:

    if not isinstance(name, str):

        raise DotValidationError("dot_name must be a string", dot_name=str(name))

    cleaned = name.strip().lower().replace("-", "_").replace(" ", "_")

    if not cleaned:

        raise DotValidationError("dot_name cannot be empty", dot_name=name)

    return cleaned





def _is_transient_error(exc: Exception) -> bool:

    """Return True if an exception represents a transient failure eligible for 1 retry."""

    if isinstance(exc, (DotValidationError, DotNotFoundError, DotApprovalRequiredError, DotExecutionDisabledError)):

        return False

    if isinstance(exc, (asyncio.TimeoutError, DotTimeoutError)):

        return True



    msg = str(exc).lower()

    transient_indicators = [

        "timeout", "timed out", "429", "rate limit", "too many requests",

        "500", "502", "503", "504", "service unavailable", "bad gateway",

        "gateway timeout", "internal server error", "overloaded", "connection reset",

        "connection error",

    ]

    return any(indicator in msg for indicator in transient_indicators)





async def _persist_execution_state(

    request_id: str,

    session_id: str,

    dot_name: str,

    provider: str | None,

    model: str | None,

    status: str,

    error_code: str | None,

    latency_ms: float,

) -> None:

    """Persist or update state in the dot_executions database table (Phase 3 & 4)."""

    try:

        from app.database import AsyncSessionLocal

        from app.models import DotExecution

        from sqlalchemy import select



        async with AsyncSessionLocal() as db:

            query = select(DotExecution).where(DotExecution.request_id == request_id)

            res = await db.execute(query)

            existing = res.scalar_one_or_none()

            if existing:

                existing.status = status

                existing.error_code = error_code

                existing.latency_ms = round(latency_ms, 2)

            else:

                record = DotExecution(

                    request_id=request_id,

                    session_id=session_id,

                    dot_name=dot_name,

                    provider=provider,

                    model=model,

                    status=status,

                    error_code=error_code,

                    latency_ms=round(latency_ms, 2),

                )

                db.add(record)

            await db.commit()

    except Exception as exc:

        logger.warning(

            "Failed to persist execution state for %s (%s, status=%s): %s",

            dot_name,

            request_id,

            status,

            exc,

        )





# Backward-compatible alias for Phase 3 telemetry persistence

_record_telemetry = _persist_execution_state



async def _record_write_audit(

    dot_name: str,

    action: str,

    request_id: str,

    details: dict[str, Any],

) -> None:

    """Record write guardrail audit event to the tamper-evident audit ledger (Phase 5.5)."""

    try:

        from app.database import AsyncSessionLocal

        from app.services.audit_logger import log_audit_event



        async with AsyncSessionLocal() as db:

            await log_audit_event(

                db=db,

                actor_type="DOT",

                actor_id=dot_name,

                action=action,

                target_type="DOT_EXECUTION",

                target_id=request_id,

                before_state=None,

                after_state=details,

            )

            await db.commit()

    except Exception as exc:

        logger.warning("Failed to record write audit for %s (%s): %s", dot_name, request_id, exc)







async def run_dot(

    name: str,

    prompt: str,

    session_id: str = "default_session",

    request_id: str | None = None,

    on_status: Callable[[str], Awaitable[None]] | None = None,

    model_override: str | None = None,

    timeout_seconds: float | None = None,

    dry_run: bool = True,

    approval_id: str | None = None,

) -> DotResult:

    """Execute a specialist dot with strict validation, state tracking, and retry policies.



    Args:

        name: Registered dot identifier (e.g. 'lead', 'web_design', 'ops').

        prompt: User task or prompt to execute.

        session_id: Stable session identifier for conversation continuity.

        request_id: Optional tracking ID. Auto-generated if omitted.

        on_status: Optional callback for streaming status updates.

        model_override: Optional model name or provider override.

        timeout_seconds: Optional timeout deadline (defaults to 120.0s).



    Returns:

        DotResult with .title, .response, .request_id, .session_id, .dot_name.



    Raises:

        DotNotFoundError: If dot name is not registered.

        DotValidationError: If name or prompt is invalid (zero retries).

        DotTimeoutError: If execution exceeds timeout_seconds.

        DotProviderError: If LLM provider or execution block fails after retry.

    """

    req_id = request_id or uuid.uuid4().hex[:12]

    timeout = timeout_seconds if (timeout_seconds is not None and timeout_seconds > 0) else DEFAULT_TIMEOUT_SECONDS



    # 1. Validation (Zero retries for validation errors)

    try:

        session_id = validate_session_id(session_id)

    except (InvalidSessionId, TypeError, ValueError) as exc:

        raise DotValidationError(

            f"Invalid session_id: {exc}",

            dot_name=name,

            request_id=req_id,

        ) from exc

    if not isinstance(prompt, str) or not prompt.strip():

        raise DotValidationError(

            "prompt must be a non-empty string",

            dot_name=name,

            request_id=req_id,

        )



    canonical_name = _normalize_name(name)

    if canonical_name not in DOTS:

        available = ", ".join(sorted(DOTS.keys()))

        raise DotNotFoundError(

            f"Unknown dot '{name}'. Available dots: {available}",

            dot_name=name,

            request_id=req_id,

        )



    dot_spec = DOTS[canonical_name]

    dot_provider = model_override or dot_spec.default_model_provider

    dot_model = dot_spec.preferred_model



    # 1b. Phase 5 Write Guardrails & Approvals Check

    if dot_spec.writes:

        if not dry_run:

            # Real mutating write requested: MUST have valid signed single-use approval token

            from app.services.approval_tokens import ApprovalDenied, verify_and_consume



            try:

                verify_and_consume(

                    approval_id,

                    scope="dot_write",

                    dot_name=canonical_name,

                    session_id=session_id,

                    prompt=prompt,

                )

            except Exception as exc:

                reason = exc.reason if isinstance(exc, ApprovalDenied) else "APPROVAL_REQUIRED"

                await _record_write_audit(

                    dot_name=canonical_name,

                    action="WRITE_DENIED",

                    request_id=req_id,

                    details={

                        "dry_run": False,

                        "approval_id": approval_id,

                        "reason": "APPROVAL_REQUIRED", "denial_reason": reason,

                        "prompt": prompt[:200],

                    },

                )

                raise DotApprovalRequiredError(

                    f"Dot '{canonical_name}' is write-capable. Real writes (dry_run=False) require prior approval.",

                    dot_name=canonical_name,

                    request_id=req_id,

                    details={"approval_id": approval_id, "reason": reason},

                ) from exc



            # Approved write: record audit and allow execution

            await _record_write_audit(

                dot_name=canonical_name,

                action="WRITE_ALLOWED",

                request_id=req_id,

                details={

                    "dry_run": False,

                    "approval_id": approval_id,

                    "status": "APPROVED",

                    "prompt": prompt[:200],

                },

            )

        else:

            # Default dry_run: guarantees zero disk/git mutations

            await _record_write_audit(

                dot_name=canonical_name,

                action="WRITE_DRY_RUN",

                request_id=req_id,

                details={

                    "dry_run": True,

                    "status": "SIMULATED",

                    "prompt": prompt[:200],

                },

            )



    # 2. State Machine: persist 'running' state

    start_time = __import__("time").perf_counter()

    status_label = "failed"

    error_code = None



    await _persist_execution_state(

        request_id=req_id,

        session_id=session_id,

        dot_name=canonical_name,

        provider=dot_provider,

        model=dot_model,

        status="running",

        error_code=None,

        latency_ms=0.0,

    )



    # 3. Execution with Transient Retry Loop (Max 2 attempts = 1 initial + 1 retry)

    max_attempts = 2

    attempt = 0

    last_exc: Exception | None = None



    try:

        while attempt < max_attempts:

            attempt += 1

            try:

                coro = execute_dot(

                    dot_name=canonical_name,

                    base_session_id=session_id,

                    user_message=prompt,

                    on_status=on_status,

                    model_override=model_override,

                )



                title, response = await asyncio.wait_for(coro, timeout=timeout)

                status_label = "completed"

                error_code = None

                return DotResult(

                    title=title,

                    response=response,

                    request_id=req_id,

                    session_id=session_id,

                    dot_name=canonical_name,

                )



            except asyncio.TimeoutError as exc:

                status_label = "timed_out"

                error_code = "TIMEOUT"

                last_exc = DotTimeoutError(

                    f"Dot '{canonical_name}' exceeded timeout of {timeout}s",

                    dot_name=canonical_name,

                    request_id=req_id,

                )

                if attempt < max_attempts and _is_transient_error(exc):

                    logger.warning(

                        "Transient timeout executing '%s' (attempt %d/%d). Retrying...",

                        canonical_name,

                        attempt,

                        max_attempts,

                    )

                    await asyncio.sleep(0.05)

                    continue

                raise last_exc from exc



            except (DotValidationError, DotNotFoundError, DotApprovalRequiredError, DotExecutionDisabledError) as exc:

                # Non-transient errors: fail immediately without retry

                status_label = "failed"

                error_code = exc.error_code

                raise exc



            except Exception as exc:

                status_label = "failed"

                error_code = getattr(exc, "error_code", "PROVIDER_ERROR")

                last_exc = exc

                if attempt < max_attempts and _is_transient_error(exc):

                    logger.warning(

                        "Transient provider failure executing '%s' (attempt %d/%d): %s. Retrying...",

                        canonical_name,

                        attempt,

                        max_attempts,

                        exc,

                    )

                    await asyncio.sleep(0.05)

                    continue



                if isinstance(exc, DotError):

                    raise exc

                raise DotProviderError(

                    f"Provider failure executing '{canonical_name}': {exc}",

                    dot_name=canonical_name,

                    request_id=req_id,

                    details={"original_exception": type(exc).__name__, "error": str(exc)},

                ) from exc



        if last_exc:

            raise last_exc



    finally:

        # 4. Final state persistence and in-memory metrics

        duration_ms = (__import__("time").perf_counter() - start_time) * 1000.0

        try:

            from app.services.observability import metrics

            metrics.increment("dot_runs_total", tags={"dot_name": canonical_name, "status": status_label})

            metrics.record_timing("dot_run_duration_ms", duration_ms, tags={"dot_name": canonical_name})

        except Exception:

            pass



        await _persist_execution_state(

            request_id=req_id,

            session_id=session_id,

            dot_name=canonical_name,

            provider=dot_provider,

            model=dot_model,

            status=status_label,

            error_code=error_code,

            latency_ms=duration_ms,

        )

