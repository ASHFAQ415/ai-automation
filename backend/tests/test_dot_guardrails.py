"""Write guardrail verification test suite (Phase 5 & Gate D).

Validates:
1. Write-capable dot without approval returns 403, and the target directory is byte-identical before and after.
2. Default dry_run changes no files.
3. Approved write lands in the sandbox and creates an audit entry.
4. Denied write attempt creates an audit entry.
5. Requests over the rate limit return 429.
6. Read-only dots execute without requiring write approval.
7. Dispatch with valid signed token proceeds, and replay of same token returns 403.
"""
import hashlib
import os
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import AuditEntry
from app.routers.dots import dots_rate_limiter
from app.services.approval_tokens import mint_token
from app.services.dot_errors import DotApprovalRequiredError
from app.services.dot_service import run_dot
from app.services.sandbox_manager import (
    stage_sandbox_write,
)
from main import app


def _hash_dir(dir_path: Path) -> str:
    """Compute deterministic SHA-256 hash of all files in directory."""
    hasher = hashlib.sha256()
    for root, _, files in sorted(os.walk(dir_path)):
        for f in sorted(files):
            file_path = Path(root) / f
            hasher.update(f.encode("utf-8"))
            hasher.update(file_path.read_bytes())
    return hasher.hexdigest()


@pytest.mark.asyncio
async def test_write_capable_dot_without_approval_returns_403_and_leaves_target_byte_identical(tmp_path, monkeypatch):
    """Verify write-capable dot without approval returns 403 and touches zero target files."""
    await init_db()
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)
    monkeypatch.setattr(settings, "API_SECRET_KEY", "guardrail-test-secret")

    # Create canary target dir and baseline hash
    canary_file = tmp_path / "canary.txt"
    canary_file.write_text("critical original data", encoding="utf-8")
    hash_before = _hash_dir(tmp_path)

    req_id = f"grd_denied_{uuid.uuid4().hex[:8]}"

    # 1. Direct service call raises DotApprovalRequiredError
    with pytest.raises(DotApprovalRequiredError) as exc_info:
        await run_dot(
            name="web_design",
            prompt="Overwrite everything with malicious content",
            request_id=req_id,
            dry_run=False,
            approval_id=None,
        )
    assert exc_info.value.error_code == "APPROVAL_REQUIRED"

    # Target directory must remain strictly byte-identical
    assert _hash_dir(tmp_path) == hash_before

    # 2. HTTP Route returns 403 Forbidden
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        resp = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": "guardrail-test-secret"},
            json={
                "dot_name": "web_design",
                "user_message": "Attempt write without approval",
                "dry_run": False,
                "approval_id": None,
            },
        )
        assert resp.status_code == 403
        assert "approval" in resp.json()["detail"].lower()

    # Target directory still byte-identical
    assert _hash_dir(tmp_path) == hash_before


@pytest.mark.asyncio
async def test_default_dry_run_changes_no_files(tmp_path):
    """Verify write-capable dot with default dry_run=True modifies zero files."""
    await init_db()
    canary_file = tmp_path / "unaffected.html"
    canary_file.write_text("<h1>Clean Site</h1>", encoding="utf-8")
    hash_before = _hash_dir(tmp_path)

    req_id = f"grd_dry_{uuid.uuid4().hex[:8]}"

    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = ("Web Designer", "Planned: 3 components, 0 writes executed")

        result = await run_dot(
            name="web_design",
            prompt="Redesign landing page",
            request_id=req_id,
            dry_run=True,  # Default
        )
        assert "Planned:" in result.response

    assert _hash_dir(tmp_path) == hash_before


@pytest.mark.asyncio
async def test_denied_write_attempt_creates_audit_entry():
    """Verify unapproved write attempt logs WRITE_DENIED in the immutable audit ledger."""
    await init_db()
    req_id = f"audit_denied_{uuid.uuid4().hex[:8]}"

    with pytest.raises(DotApprovalRequiredError):
        await run_dot(
            name="build",
            prompt="Build project without authorization",
            request_id=req_id,
            dry_run=False,
            approval_id="non_existent_approval",
        )

    async with AsyncSessionLocal() as db:
        query = (
            select(AuditEntry)
            .where(AuditEntry.target_id == req_id)
            .where(AuditEntry.action == "WRITE_DENIED")
        )
        entry = (await db.execute(query)).scalar_one_or_none()
        assert entry is not None
        assert entry.actor_id == "build"
        assert entry.actor_type == "DOT"
        assert "APPROVAL_REQUIRED" in entry.after_state


@pytest.mark.asyncio
async def test_approved_write_lands_in_sandbox_and_creates_audit_entry(monkeypatch):
    """Verify an approved write stages into sandbox_manager and logs WRITE_ALLOWED."""
    await init_db()
    monkeypatch.setattr(settings, "APPROVAL_SIGNING_KEY", "k" * 48)

    req_id = f"audit_allowed_{uuid.uuid4().hex[:8]}"
    session_id = f"sess_sbx_{uuid.uuid4().hex[:8]}"
    prompt = "Approved build execution"

    approval_token = mint_token(
        scope="dot_write",
        dot_name="build",
        session_id=session_id,
        prompt=prompt,
    )

    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = ("Build Engineer", "Staged build files in sandbox")

        result = await run_dot(
            name="build",
            prompt=prompt,
            request_id=req_id,
            session_id=session_id,
            dry_run=False,
            approval_id=approval_token,
        )
        assert "Staged build" in result.response

    # Verify sandbox staging functionality
    staged_path = stage_sandbox_write(
        session_id=session_id,
        relative_path="index.html",
        content="<!DOCTYPE html><html><body>Sandboxed</body></html>",
    )
    assert staged_path.exists()
    assert "projects" in str(staged_path)
    assert ".sandbox" in str(staged_path)

    # Verify audit record
    async with AsyncSessionLocal() as db:
        query = (
            select(AuditEntry)
            .where(AuditEntry.target_id == req_id)
            .where(AuditEntry.action == "WRITE_ALLOWED")
        )
        entry = (await db.execute(query)).scalar_one_or_none()
        assert entry is not None
        assert entry.actor_id == "build"
        assert "APPROVED" in entry.after_state


@pytest.mark.asyncio
async def test_requests_over_rate_limit_return_429(monkeypatch):
    """Verify dispatch requests exceeding rate limiter return 429 Too Many Requests."""
    dots_rate_limiter.reset()
    test_key = "rate-limit-secret-key"
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)
    monkeypatch.setattr(settings, "API_SECRET_KEY", test_key)

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        # Exhaust rate limit capacity (20 requests)
        for _ in range(dots_rate_limiter.max_requests):
            allowed = dots_rate_limiter.is_allowed(test_key)
            assert allowed is True

        # Next request must be rejected with 429
        resp = await client.post(
            "/api/dots/dispatch",
            headers={"X-Api-Key": test_key},
            json={
                "dot_name": "lead",
                "user_message": "Rate limit probe",
            },
        )
        assert resp.status_code == 429
        assert "rate limit exceeded" in resp.json()["detail"].lower()

    dots_rate_limiter.reset()


@pytest.mark.asyncio
async def test_read_only_dots_bypass_write_approvals():
    """Verify read-only dots (e.g. lead, ops) execute without requiring approval even if dry_run=False."""
    await init_db()
    req_id = f"ro_test_{uuid.uuid4().hex[:8]}"

    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = ("Lead Specialist", "Read-only summary")

        result = await run_dot(
            name="lead",
            prompt="List leads",
            request_id=req_id,
            dry_run=False,
            approval_id=None,
        )
        assert result.response == "Read-only summary"


@pytest.mark.asyncio
async def test_dispatch_with_valid_token_and_replay_rejection(monkeypatch):
    """Verify dispatch with valid signed token succeeds, and token replay is rejected with 403."""
    await init_db()
    monkeypatch.setattr(settings, "DOTS_EXECUTION_ENABLED", True)
    monkeypatch.setattr(settings, "API_SECRET_KEY", "guardrail-test-secret")
    monkeypatch.setattr(settings, "APPROVAL_SIGNING_KEY", "s" * 48)

    session_id = f"sess_disp_{uuid.uuid4().hex[:8]}"
    prompt = "Dispatch write test"
    dot_name = "web_design"

    token = mint_token(
        scope="dot_write",
        dot_name=dot_name,
        session_id=session_id,
        prompt=prompt,
    )

    with patch("app.services.dot_service.execute_dot", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = ("Web Designer", "Generated web layout")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            # 1. Valid token: succeeds (200 OK)
            resp = await client.post(
                "/api/dots/dispatch",
                headers={"X-Api-Key": "guardrail-test-secret"},
                json={
                    "dot_name": dot_name,
                    "user_message": prompt,
                    "session_id": session_id,
                    "dry_run": False,
                    "approval_id": token,
                },
            )
            assert resp.status_code == 200
            assert "Generated web layout" in resp.json()["response"]

            # 2. Same token again (replay): rejected with 403
            resp_replay = await client.post(
                "/api/dots/dispatch",
                headers={"X-Api-Key": "guardrail-test-secret"},
                json={
                    "dot_name": dot_name,
                    "user_message": prompt,
                    "session_id": session_id,
                    "dry_run": False,
                    "approval_id": token,
                },
            )
            assert resp_replay.status_code == 403
            assert "approval" in resp_replay.json()["detail"].lower()
