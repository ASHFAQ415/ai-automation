"""Unit and regression tests for dot service layer and error contracts (Phase 1)."""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.services.dot_errors import (
    DotApprovalRequiredError,
    DotExecutionDisabledError,
    DotNotFoundError,
    DotProviderError,
    DotTimeoutError,
    DotValidationError,
)
from app.services.dot_service import DotResult, run_dot
from app.services.dots_engine import DOTS, get_specialist_dot_for_file


@pytest.mark.asyncio
async def test_run_dot_valid_execution():
    """Verify run_dot executes cleanly and unpacks as (title, response)."""
    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = ("Test Dot", "Simulated dot response")

        result = await run_dot(
            name="lead",
            prompt="Analyze inbound leads",
            session_id="test_session",
            request_id="req_123",
        )

        assert isinstance(result, DotResult)
        assert result.title == "Test Dot"
        assert result.response == "Simulated dot response"
        assert result.request_id == "req_123"
        assert result.dot_name == "lead"

        # Verify tuple unpacking backwards compatibility
        title, response = result
        assert title == "Test Dot"
        assert response == "Simulated dot response"

        mock_exec.assert_awaited_once_with(
            dot_name="lead",
            base_session_id="test_session",
            user_message="Analyze inbound leads",
            on_status=None,
            model_override=None,
        )


@pytest.mark.asyncio
async def test_unknown_dot_raises_dot_not_found_and_never_calls_provider():
    """Verify unknown dot raises DotNotFoundError with code DOT_NOT_FOUND and never calls execute_dot."""
    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        with pytest.raises(DotNotFoundError) as exc_info:
            await run_dot(
                name="non_existent_dot_xyz",
                prompt="Do something impossible",
            )

        err = exc_info.value
        assert err.error_code == "DOT_NOT_FOUND"
        assert "non_existent_dot_xyz" in err.message
        mock_exec.assert_not_called()


@pytest.mark.asyncio
async def test_malformed_inputs_raise_dot_validation_error():
    """Verify empty names or empty prompts fail fast with VALIDATION_ERROR."""
    with pytest.raises(DotValidationError) as exc_name:
        await run_dot(name="", prompt="Valid prompt")
    assert exc_name.value.error_code == "VALIDATION_ERROR"

    with pytest.raises(DotValidationError) as exc_space:
        await run_dot(name="   ", prompt="Valid prompt")
    assert exc_space.value.error_code == "VALIDATION_ERROR"

    with pytest.raises(DotValidationError) as exc_prompt:
        await run_dot(name="lead", prompt="   ")
    assert exc_prompt.value.error_code == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_timeout_maps_to_dot_timeout_error():
    """Verify timeout produces DotTimeoutError with TIMEOUT code."""
    async def slow_execution(*args, **kwargs):
        await asyncio.sleep(0.5)
        return ("Slow", "Done")

    with patch("app.services.dot_service.execute_dot", side_effect=slow_execution):
        with pytest.raises(DotTimeoutError) as exc_info:
            await run_dot(
                name="lead",
                prompt="Long running query",
                timeout_seconds=0.05,
            )

        assert exc_info.value.error_code == "TIMEOUT"


@pytest.mark.asyncio
async def test_provider_error_mapping():
    """Verify arbitrary internal execution failures map to DotProviderError."""
    with patch("app.services.dot_service.execute_dot", side_effect=RuntimeError("Groq API disconnected")):
        with pytest.raises(DotProviderError) as exc_info:
            await run_dot(
                name="lead",
                prompt="Trigger provider failure",
            )

        err = exc_info.value
        assert err.error_code == "PROVIDER_ERROR"
        assert "Groq API disconnected" in err.message


def test_error_hierarchy_codes():
    """Verify each specialized DotError class maps to exactly one standard code."""
    assert DotNotFoundError("not found").error_code == "DOT_NOT_FOUND"
    assert DotValidationError("invalid").error_code == "VALIDATION_ERROR"
    assert DotProviderError("fail").error_code == "PROVIDER_ERROR"
    assert DotTimeoutError().error_code == "TIMEOUT"
    assert DotExecutionDisabledError().error_code == "EXECUTION_DISABLED"
    assert DotApprovalRequiredError().error_code == "APPROVAL_REQUIRED"


def test_specialist_dot_routing_has_no_silent_lead_fallback():
    """Verify unmatched file types never silently fall back to lead CRM dot."""
    with patch.dict(DOTS, {"build": None}, clear=False):
        # When build dot is also missing, an unmatched file must raise DotNotFoundError, NOT return lead
        with pytest.raises(DotNotFoundError) as exc_info:
            get_specialist_dot_for_file("unsupported.xyz123", "mystery_step")
        assert "Lead fallback is disabled" in str(exc_info.value)



def test_regression_scanner_prevents_silent_lead_fallback_literal():
    """Regression test: fail the build if DOTS['lead'] fallback literal is reintroduced in dots_engine.py."""
    import re
    from pathlib import Path

    engine_file = Path(__file__).resolve().parents[1] / "app" / "services" / "dots_engine.py"
    content = engine_file.read_text(encoding="utf-8")

    # Check that return DOTS["lead"] or return DOTS['lead'] does not appear in get_specialist_dot_for_file
    func_match = re.search(r"def get_specialist_dot_for_file\b[\s\S]+?(?=\ndef\s|\Z)", content)
    assert func_match is not None, "get_specialist_dot_for_file not found in dots_engine.py"
    func_body = func_match.group(0)

    assert 'DOTS["lead"]' not in func_body and "DOTS['lead']" not in func_body, (
        "Regression detected: silent fallback to DOTS['lead'] was reintroduced in get_specialist_dot_for_file!"
    )

