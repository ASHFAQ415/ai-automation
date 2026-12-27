"""Safe, workspace-contained file_management capabilities (Phase 5 #1 ranked gap).

Every path is strictly confined to `allowed_roots`. No arbitrary deletions.
Registers into `TOOL_REGISTRY` with full ToolSpec contracts (zero planner/executor edits).
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from computer_use.models import RiskTier
from computer_use.tools.registry import GenericOutput, TextOutput, ToolSpec, ToolTier, register_tool


class ListFilesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    directory: str = Field(..., min_length=1, max_length=400)
    pattern: str = Field(default="*", max_length=80)


class MoveFileArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    src: str = Field(..., min_length=1, max_length=400)
    dst: str = Field(..., min_length=1, max_length=400)


class ZipDirArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    src_dir: str = Field(..., min_length=1, max_length=400)
    archive_path: str = Field(..., min_length=1, max_length=400)


def _ensure_within_roots(raw_path: str, allowed_roots: list[Path]) -> Path:
    resolved = Path(raw_path).resolve()
    for root in allowed_roots:
        r = root.resolve()
        if resolved == r or r in resolved.parents:
            return resolved
    raise ValueError(f"Path '{raw_path}' escapes allowed workspace roots.")


def register_file_management_capabilities(allowed_roots: list[Path]) -> list[str]:
    """Register file_list (T0), file_move (T1), and file_zip (T1) into TOOL_REGISTRY."""
    roots = [Path(r).resolve() for r in allowed_roots]

    def _list_files(args: dict[str, Any]) -> str:
        target = _ensure_within_roots(str(args["directory"]), roots)
        if not target.is_dir():
            raise FileNotFoundError(f"Directory not found: {target}")
        pat = str(args.get("pattern") or "*")
        items = sorted(p.name for p in target.glob(pat))[:200]
        return "\n".join(items)

    def _move_file(args: dict[str, Any]) -> str:
        src = _ensure_within_roots(str(args["src"]), roots)
        dst = _ensure_within_roots(str(args["dst"]), roots)
        if not src.is_file():
            raise FileNotFoundError(f"Source file not found: {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return str(dst)

    def _zip_dir(args: dict[str, Any]) -> str:
        src_dir = _ensure_within_roots(str(args["src_dir"]), roots)
        archive = _ensure_within_roots(str(args["archive_path"]), roots)
        if not src_dir.is_dir():
            raise FileNotFoundError(f"Source directory not found: {src_dir}")
        archive.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(src_dir.rglob("*")):
                if item.is_file():
                    zf.write(item, arcname=item.relative_to(src_dir))
        return str(archive)

    specs = [
        ToolSpec(
            name="file_list",
            tier=ToolTier.T0_READ_ONLY,
            risk_tier=RiskTier.READ_ONLY,
            description="List files inside an allowed workspace directory.",
            schema_cls=ListFilesArgs,
            output_schema=TextOutput,
            verify_description="Returns newline-separated names inside allowed root.",
            undo_strategy="none (read-only)",
            timeout_s=10.0,
            test_ref="computer_use/evals/test_wiring_end_to_end.py",
            mutating=False,
            handler=_list_files,
        ),
        ToolSpec(
            name="file_move",
            tier=ToolTier.T1_REVERSIBLE,
            risk_tier=RiskTier.REVERSIBLE,
            description="Move a file within allowed workspace roots (requires approval).",
            schema_cls=MoveFileArgs,
            output_schema=GenericOutput,
            verify_description="Destination file exists and source path no longer exists.",
            verify_fn=lambda args, out: (
                Path(str(out)).is_file() and not Path(str(args["src"])).exists(),
                "Move verification failed.",
            ),
            undo_strategy="Move destination back to source path.",
            timeout_s=15.0,
            test_ref="computer_use/evals/test_wiring_end_to_end.py",
            mutating=True,
            handler=_move_file,
        ),
        ToolSpec(
            name="file_zip",
            tier=ToolTier.T1_REVERSIBLE,
            risk_tier=RiskTier.REVERSIBLE,
            description="Compress a directory within allowed workspace roots to a .zip archive.",
            schema_cls=ZipDirArgs,
            output_schema=GenericOutput,
            verify_description="Archive exists and passes zipfile integrity check.",
            verify_fn=lambda _args, out: (
                Path(str(out)).is_file() and zipfile.is_zipfile(str(out)),
                "Created zip failed integrity check.",
            ),
            undo_strategy="Delete the newly created .zip archive.",
            timeout_s=30.0,
            test_ref="computer_use/evals/test_wiring_end_to_end.py",
            mutating=True,
            handler=_zip_dir,
        ),
    ]
    for s in specs:
        register_tool(s)
    return [s.name for s in specs]
