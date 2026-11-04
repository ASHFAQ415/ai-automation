"""Tests for sandbox promotion CLI and security enforcement (Task 7 & Gate S7).

Validates:
1. No token is denied and audited.
2. A valid token copies files byte-identically and audits PROMOTION_ALLOWED.
3. Replaying the same token is denied (single-use enforcement).
4. A '..' path traversal in sandbox files is denied.
5. Symlinks in the sandbox are strictly prohibited.
6. Default dry-run copies nothing to the destination.
"""
from __future__ import annotations

import os
import uuid

import pytest
from sqlalchemy import select

from app.cli.promote import promote
from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import AuditEntry
from app.services.approval_tokens import mint_token
from app.services.sandbox_manager import get_sandbox_dir, stage_sandbox_write


@pytest.fixture(autouse=True)
def _setup_signing_key(monkeypatch):
    monkeypatch.setattr(settings, "APPROVAL_SIGNING_KEY", "p" * 48)


@pytest.mark.asyncio
async def test_promotion_default_dry_run_copies_nothing(tmp_path, monkeypatch):
    """Default dry-run mode lists files and copies nothing to destination."""
    await init_db()
    session_id = f"sess_dry_{uuid.uuid4().hex[:8]}"
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("app.cli.promote.BASE_DIR", tmp_path)

    # Stage a file in sandbox
    staged = stage_sandbox_write(session_id, "app.py", "print('hello dry run')")
    assert staged.exists()

    # Dry run promotion
    exit_code = promote(
        sandbox=session_id,
        token=None,
        destination="dest",
        apply=False,
    )
    assert exit_code == 0

    # Ensure destination remains empty
    assert not (dest_dir / "app.py").exists()

    # Audit check
    async with AsyncSessionLocal() as db:
        query = select(AuditEntry).where(AuditEntry.action == "PROMOTION_DRY_RUN")
        entry = (await db.execute(query)).scalars().first()
        assert entry is not None


@pytest.mark.asyncio
async def test_promotion_without_token_is_denied_and_audited(tmp_path, monkeypatch):
    """Applying promotion without an approval token is denied and logged."""
    await init_db()
    session_id = f"sess_notok_{uuid.uuid4().hex[:8]}"
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("app.cli.promote.BASE_DIR", tmp_path)

    stage_sandbox_write(session_id, "main.py", "x = 1")

    exit_code = promote(
        sandbox=session_id,
        token=None,
        destination="dest",
        apply=True,
    )
    assert exit_code == 1
    assert not (dest_dir / "main.py").exists()

    async with AsyncSessionLocal() as db:
        query = select(AuditEntry).where(
            AuditEntry.action == "PROMOTION_DENIED",
        )
        entry = (await db.execute(query)).scalars().first()
        assert entry is not None
        assert "missing_token" in entry.after_state


@pytest.mark.asyncio
async def test_promotion_with_valid_token_copies_byte_identical(tmp_path, monkeypatch):
    """Valid signed token copies file byte-identically into destination."""
    await init_db()
    session_id = f"sess_valid_{uuid.uuid4().hex[:8]}"
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("app.cli.promote.BASE_DIR", tmp_path)

    content = "print('authentic code artifact with unicode \u2764')"
    staged = stage_sandbox_write(session_id, "sub/index.html", content)
    assert staged.exists()

    token = mint_token(scope="sandbox_promote", session_id=session_id)

    exit_code = promote(
        sandbox=session_id,
        token=token,
        destination="dest",
        apply=True,
    )
    assert exit_code == 0

    dest_file = dest_dir / "sub" / "index.html"
    assert dest_file.exists()
    assert dest_file.read_text(encoding="utf-8") == content

    # Check byte-identical
    assert dest_file.read_bytes() == staged.read_bytes()

    # Replay test: using same token again fails
    replay_exit = promote(
        sandbox=session_id,
        token=token,
        destination="dest",
        apply=True,
    )
    assert replay_exit == 1


@pytest.mark.asyncio
async def test_promotion_rejects_path_traversal(tmp_path, monkeypatch):
    """Relative paths attempting to escape the sandbox root are rejected."""
    await init_db()
    session_id = f"sess_esc_{uuid.uuid4().hex[:8]}"
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("app.cli.promote.BASE_DIR", tmp_path)

    stage_sandbox_write(session_id, "safe.txt", "safe")
    token = mint_token(scope="sandbox_promote", session_id=session_id)

    exit_code = promote(
        sandbox=session_id,
        token=token,
        destination="dest",
        relative_path="../escape.txt",
        apply=True,
    )
    assert exit_code == 1


@pytest.mark.asyncio
async def test_promotion_rejects_symlinks(tmp_path, monkeypatch):
    """Symlinks staged in the sandbox are detected and denied."""
    await init_db()
    session_id = f"sess_sym_{uuid.uuid4().hex[:8]}"
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("app.cli.promote.BASE_DIR", tmp_path)

    sdir = get_sandbox_dir(session_id)
    target_file = tmp_path / "external_target.txt"
    target_file.write_text("sensitive external host file", encoding="utf-8")

    link_path = sdir / "symlink_file.txt"
    try:
        os.symlink(target_file, link_path)
    except (OSError, NotImplementedError):
        # On Windows without developer mode/admin privileges, symlinks might not be creatable
        pytest.skip("Symlink creation not permitted in this environment")

    token = mint_token(scope="sandbox_promote", session_id=session_id)

    exit_code = promote(
        sandbox=session_id,
        token=token,
        destination="dest",
        apply=True,
    )
    assert exit_code == 1
    assert not (dest_dir / "symlink_file.txt").exists()
