"""CLI tool to promote sandboxed deliverables to production destination.

Usage:
    python -m app.cli.promote --sandbox <id-or-path> [--apply] --token <promote-token> [--destination <dest>]
"""
from __future__ import annotations

import argparse
import asyncio
import concurrent.futures

def _run_async(coro):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    return _run_async(coro)
import os
import sys
import uuid
from pathlib import Path
from typing import Any, Optional

from app.config import BASE_DIR
from app.services.approval_tokens import ApprovalDenied, verify_and_consume
from app.services.sandbox_manager import get_sandbox_dir, promote_sandbox_write
from app.services.session_ids import PathEscapeError, resolve_inside, validate_session_id


async def _record_audit(
    action: str,
    actor_id: str,
    target_id: str,
    details: dict[str, Any],
) -> None:
    try:
        from app.database import AsyncSessionLocal
        from app.services.audit_logger import log_audit_event

        async with AsyncSessionLocal() as db:
            await log_audit_event(
                db=db,
                actor_type="OPERATOR_CLI",
                actor_id=actor_id,
                action=action,
                target_type="SANDBOX_PROMOTION",
                target_id=target_id,
                before_state=None,
                after_state=details,
            )
            await db.commit()
    except Exception as exc:
        sys.stderr.write(f"Warning: Audit logging failed: {exc}\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.promote",
        description="Promote sandboxed deliverables to production destination directory.",
    )
    parser.add_argument(
        "--sandbox",
        "--sandbox-id",
        "-s",
        dest="sandbox",
        required=True,
        help="Sandbox ID or path.",
    )
    parser.add_argument(
        "--token",
        "-t",
        default=None,
        help="Signed single-use approval token with scope 'sandbox_promote'.",
    )
    parser.add_argument(
        "--destination",
        "-d",
        default="projects",
        help="Destination directory relative to project root (default: 'projects').",
    )
    parser.add_argument(
        "--relative-path",
        "-r",
        default=None,
        help="Specific relative file to promote. If omitted, promotes all files in sandbox.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Actually apply changes. Default is dry-run.",
    )
    return parser.parse_args(argv)


def promote(
    sandbox: str,
    token: Optional[str] = None,
    destination: str = "projects",
    relative_path: Optional[str] = None,
    apply: bool = False,
) -> int:
    req_id = f"promo_{uuid.uuid4().hex[:8]}"

    # Extract clean session id
    raw_id = sandbox.strip()
    if "/" in raw_id or "\\" in raw_id:
        sandbox_id = Path(raw_id).name
    else:
        sandbox_id = raw_id

    try:
        clean_session_id = validate_session_id(sandbox_id)
    except Exception as exc:
        sys.stderr.write(f"Invalid sandbox session id: {sandbox_id} ({exc})\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DENIED",
                actor_id="promote_cli",
                target_id=req_id,
                details={"reason": "invalid_session_id", "sandbox": sandbox},
            )
        )
        return 1

    try:
        sdir = get_sandbox_dir(clean_session_id)
    except Exception as exc:
        sys.stderr.write(f"Error resolving sandbox directory: {exc}\n")
        return 1

    if not sdir.exists():
        sys.stderr.write(f"Sandbox directory does not exist: {sdir}\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DENIED",
                actor_id="promote_cli",
                target_id=req_id,
                details={"reason": "sandbox_not_found", "sandbox_id": clean_session_id},
            )
        )
        return 1

    # Resolve destination directory inside BASE_DIR
    try:
        dest_dir = resolve_inside(BASE_DIR, destination)
    except PathEscapeError as exc:
        sys.stderr.write(f"Destination path escape detected: {destination} ({exc})\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DENIED",
                actor_id="promote_cli",
                target_id=req_id,
                details={"reason": "destination_path_escape", "destination": destination},
            )
        )
        return 1

    # Identify files to promote
    staged_rel_paths: list[str] = []
    if relative_path:
        staged_rel_paths = [relative_path]
    else:
        for p in sorted(sdir.rglob("*")):
            if p.is_file() and not p.name.startswith(".lock"):
                staged_rel_paths.append(p.relative_to(sdir).as_posix())

    if not staged_rel_paths:
        sys.stdout.write("No files staged in sandbox to promote.\n")
        return 0

    # Validate each candidate file for containment and refuse symlinks
    for rel_p in staged_rel_paths:
        try:
            resolved_src = resolve_inside(sdir, rel_p)
        except PathEscapeError as exc:
            sys.stderr.write(f"Sandbox path traversal detected: {rel_p} ({exc})\n")
            _run_async(
                _record_audit(
                    action="PROMOTION_DENIED",
                    actor_id="promote_cli",
                    target_id=req_id,
                    details={"reason": "path_traversal", "file": rel_p},
                )
            )
            return 1

        if resolved_src.is_symlink() or os.path.islink(resolved_src):
            sys.stderr.write(f"Symlinks are strictly prohibited in sandbox promotion: {rel_p}\n")
            _run_async(
                _record_audit(
                    action="PROMOTION_DENIED",
                    actor_id="promote_cli",
                    target_id=req_id,
                    details={"reason": "symlink_prohibited", "file": rel_p},
                )
            )
            return 1

    # Default dry run mode: list files and modify nothing
    if not apply:
        sys.stdout.write(f"DRY RUN: Sandbox promotion for '{clean_session_id}' -> '{dest_dir}':\n")
        for rel_p in staged_rel_paths:
            sys.stdout.write(f"  [WOULD COPY] {rel_p}\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DRY_RUN",
                actor_id="promote_cli",
                target_id=req_id,
                details={
                    "sandbox_id": clean_session_id,
                    "destination": str(dest_dir),
                    "file_count": len(staged_rel_paths),
                },
            )
        )
        return 0

    # Real Promotion (--apply): Requires valid single-use token
    if not token:
        sys.stderr.write("Error: --token is required when --apply is specified.\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DENIED",
                actor_id="promote_cli",
                target_id=req_id,
                details={"reason": "missing_token", "sandbox_id": clean_session_id},
            )
        )
        return 1

    try:
        verify_and_consume(
            token,
            scope="sandbox_promote",
            session_id=clean_session_id,
        )
    except ApprovalDenied as exc:
        sys.stderr.write(f"Approval denied: {exc.reason}\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DENIED",
                actor_id="promote_cli",
                target_id=req_id,
                details={"reason": exc.reason, "sandbox_id": clean_session_id},
            )
        )
        return 1
    except Exception as exc:
        sys.stderr.write(f"Verification failed: {exc}\n")
        _run_async(
            _record_audit(
                action="PROMOTION_DENIED",
                actor_id="promote_cli",
                target_id=req_id,
                details={"reason": str(exc), "sandbox_id": clean_session_id},
            )
        )
        return 1

    # Execute promotion using promote_sandbox_write
    promoted_files = []
    for rel_p in staged_rel_paths:
        out_path = promote_sandbox_write(
            session_id=clean_session_id,
            relative_path=rel_p,
            destination_dir=dest_dir,
            approval_id=token,
        )
        promoted_files.append(str(out_path))
        sys.stdout.write(f"Promoted: {rel_p} -> {out_path}\n")

    _run_async(
        _record_audit(
            action="PROMOTION_ALLOWED",
            actor_id="promote_cli",
            target_id=req_id,
            details={
                "sandbox_id": clean_session_id,
                "destination": str(dest_dir),
                "promoted_count": len(promoted_files),
            },
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    return promote(
        sandbox=args.sandbox,
        token=args.token,
        destination=args.destination,
        relative_path=args.relative_path,
        apply=args.apply,
    )


if __name__ == "__main__":
    sys.exit(main())
