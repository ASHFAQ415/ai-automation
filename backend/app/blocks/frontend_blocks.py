"""Frontend Engineering Blocks for FALTU Swarm.

Implements typed AutoGPT-style Blocks for autonomous frontend engineering:
- FrontendInspectBlock:      Reads and returns project structure tree + frontend file contents
- FrontendCreateFileBlock:   Creates/overwrites HTML/CSS/JS/TS files with content validation
- FrontendQualityScoreBlock: Runs the FRONTEND_PLAN.md 100-point slop detection rubric
"""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any, ClassVar, Optional, Type

from pydantic import Field

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)

logger = logging.getLogger("frontend_blocks")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FRONTEND_EXTENSIONS = {
    ".html", ".htm", ".css", ".js", ".ts", ".tsx", ".jsx",
    ".vue", ".svelte", ".json", ".md", ".txt", ".svg",
}

_SLOP_PATTERNS = [
    # Gradients
    (r"linear-gradient|radial-gradient|conic-gradient", "gradient"),
    # Floating gradient blobs or aurora effects (Phase 8 Slop Check)
    (r"(?:gradient-blob|aurora-effect|mesh-gradient|blur-blob|glow-blob)", "gradient_blob"),
    # AI palette tells
    (r"#(?:6366f1|8b5cf6|a855f7|7c3aed|4f46e5|d946ef)\b|indigo-|violet-|purple-|fuchsia-", "ai_palette"),
    # Glassmorphism
    (r"backdrop-filter|backdrop-blur|blur\(\d", "glassmorphism"),
    # Animations banned
    (r"animate-(?:bounce|pulse|ping)", "banned_animation"),
    # Over-rounding
    (r"rounded-(?:2xl|3xl)|border-radius:\s*(?:2rem|1\.5rem)", "over_rounded"),
    # Placeholder content
    (r"Lorem ipsum|John Doe|Jane Doe|Acme Inc\b", "placeholder_content"),
    # Hype copy & AI clichés
    (r"\b(?:Seamless|Supercharge|Unlock|Effortless|Revolutionary|Next-gen|Cutting-edge|Empower|Elevate|Game-changer)\b", "hype_copy"),
    # "Welcome back, [Name]" taking excessive hero space (Phase 8 Slop Check)
    (r"Welcome back,\s*[A-Za-z]+", "welcome_back_hero"),
    # Raw hex in components (not tokens file)
    (r"(?:color|background(?:-color)?):\s*#[0-9a-fA-F]{3,8}\b", "raw_hex"),
]


def _scan_slop(content: str, filename: str) -> list[dict[str, Any]]:
    """Run slop detection patterns against file content. Returns list of findings."""
    # Skip tokens/variables files from raw hex check
    is_tokens_file = "token" in filename.lower() or "variables" in filename.lower() or "theme" in filename.lower()
    findings: list[dict[str, Any]] = []
    for pattern, label in _SLOP_PATTERNS:
        if label == "raw_hex" and is_tokens_file:
            continue
        try:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.UNICODE))
            if matches:
                findings.append({
                    "type": label,
                    "pattern": pattern,
                    "count": len(matches),
                    "first_match": matches[0].group()[:60],
                })
        except Exception:
            pass
    return findings


def _get_frontend_tree(project_root: str, max_depth: int = 4) -> str:
    """Return a tree listing of frontend-relevant files."""
    root = Path(project_root)
    if not root.exists():
        return f"[path not found: {project_root}]"

    lines: list[str] = [f"📁 {root.name}/"]
    _walk_tree(root, lines, prefix="  ", depth=0, max_depth=max_depth)
    return "\n".join(lines[:300])  # cap at 300 lines


def _walk_tree(path: Path, lines: list[str], prefix: str, depth: int, max_depth: int) -> None:
    if depth >= max_depth:
        return
    try:
        entries = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
    except PermissionError:
        return
    skip_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv", ".next", "dist", "build", ".cache"}
    for entry in entries:
        if entry.name.startswith(".") and entry.name not in {".env.example"}:
            continue
        if entry.is_dir():
            if entry.name in skip_dirs:
                continue
            lines.append(f"{prefix}📁 {entry.name}/")
            _walk_tree(entry, lines, prefix + "  ", depth + 1, max_depth)
        elif entry.suffix in _FRONTEND_EXTENSIONS:
            size = entry.stat().st_size
            size_str = f"{size:,}B" if size < 1024 else f"{size // 1024}KB"
            lines.append(f"{prefix}📄 {entry.name} ({size_str})")


# ==============================================================================
# 1. FRONTEND INSPECT BLOCK
# ==============================================================================

class FrontendInspectInput(BlockInput):
    project_path: str = Field(
        description="Absolute or relative path to the project root or frontend directory to inspect.",
    )
    read_files: list[str] = Field(
        default_factory=list,
        description=(
            "Optional list of specific file paths (relative to project_path) to read and return full content. "
            "If empty, returns only the directory tree."
        ),
    )
    max_file_bytes: int = Field(
        default=32_000,
        description="Maximum bytes to read per file (default 32KB to avoid context overflow).",
    )


class FrontendInspectOutput(BlockOutput):
    project_tree: str = Field(default="", description="Directory tree of frontend-relevant files.")
    file_contents: dict[str, str] = Field(
        default_factory=dict,
        description="Map of relative file path → file content for each requested file.",
    )
    summary: str = Field(default="", description="Brief summary: file counts by type.")


@register_block
class FrontendInspectBlock(Block):
    id: ClassVar[str] = "frontend_inspect"
    name: ClassVar[str] = "Inspect Frontend Project"
    description: ClassVar[str] = (
        "Reads the frontend project directory structure and optionally returns full content of specified files. "
        "Use this FIRST before modifying any frontend — understand the existing architecture before changing it."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = FrontendInspectInput
    output_schema: ClassVar[Type[BlockOutput]] = FrontendInspectOutput

    async def run(self, input_data: FrontendInspectInput) -> FrontendInspectOutput:
        root = Path(input_data.project_path)
        tree = _get_frontend_tree(str(root))

        file_contents: dict[str, str] = {}
        for rel_path in input_data.read_files:
            full = root / rel_path
            try:
                content = full.read_bytes()[: input_data.max_file_bytes].decode("utf-8", errors="replace")
                file_contents[rel_path] = content
            except FileNotFoundError:
                file_contents[rel_path] = f"[FILE NOT FOUND: {full}]"
            except Exception as exc:
                file_contents[rel_path] = f"[READ ERROR: {exc}]"

        # Count by extension
        counts: dict[str, int] = {}
        for line in tree.split("\n"):
            for ext in _FRONTEND_EXTENSIONS:
                if line.endswith(f"({ext.lstrip('.')})") or ext in line:
                    counts[ext] = counts.get(ext, 0) + 1
        summary = "Files: " + ", ".join(f"{v}×{k}" for k, v in sorted(counts.items()) if v > 0)

        return FrontendInspectOutput(
            project_tree=tree,
            file_contents=file_contents,
            summary=summary or "Directory read complete.",
        )


# ==============================================================================
# 2. FRONTEND CREATE FILE BLOCK
# ==============================================================================

class FrontendCreateFileInput(BlockInput):
    file_path: str = Field(
        description="Absolute path to the file to create or overwrite (HTML, CSS, JS, TS, etc.).",
    )
    content: str = Field(
        description="Full file content to write. Must be complete, production-ready code — no placeholders.",
    )
    overwrite: bool = Field(
        default=True,
        description="If True (default), overwrites an existing file. Set False to only create new files.",
    )
    validate_no_placeholders: bool = Field(
        default=True,
        description="If True, refuses to write files containing 'TODO', 'FIXME', 'Lorem ipsum', 'placeholder'.",
    )


class FrontendCreateFileOutput(BlockOutput):
    success: bool = Field(default=False)
    file_path: str = Field(default="")
    bytes_written: int = Field(default=0)
    slop_findings: list[dict[str, Any]] = Field(
        default_factory=list,
        description="List of slop patterns detected in the content (warnings, not blocking).",
    )
    message: str = Field(default="")


@register_block
class FrontendCreateFileBlock(Block):
    id: ClassVar[str] = "frontend_create"
    name: ClassVar[str] = "Create / Overwrite Frontend File"
    description: ClassVar[str] = (
        "Creates or overwrites an HTML, CSS, JS, TS, or any frontend file with the given content. "
        "Validates that content is production-ready (no placeholders) and runs slop detection as a warning."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = FrontendCreateFileInput
    output_schema: ClassVar[Type[BlockOutput]] = FrontendCreateFileOutput

    async def run(self, input_data: FrontendCreateFileInput) -> FrontendCreateFileOutput:
        file_path = Path(input_data.file_path)

        # Placeholder guard
        if input_data.validate_no_placeholders:
            bad = ["TODO:", "FIXME:", "Lorem ipsum", "placeholder text", "coming soon", "under construction"]
            for marker in bad:
                if marker.lower() in input_data.content.lower():
                    return FrontendCreateFileOutput(
                        success=False,
                        file_path=str(file_path),
                        bytes_written=0,
                        message=(
                            f"BLOCKED: Content contains placeholder marker '{marker}'. "
                            "Write complete, production-ready code before saving."
                        ),
                    )

        # Overwrite guard
        if file_path.exists() and not input_data.overwrite:
            return FrontendCreateFileOutput(
                success=False,
                file_path=str(file_path),
                bytes_written=0,
                message=f"BLOCKED: File already exists and overwrite=False: {file_path}",
            )

        # Write
        file_path.parent.mkdir(parents=True, exist_ok=True)
        encoded = input_data.content.encode("utf-8")
        file_path.write_bytes(encoded)

        # Slop scan (warnings only)
        slop = _scan_slop(input_data.content, file_path.name)
        slop_msg = ""
        if slop:
            slop_names = [f["type"] for f in slop]
            slop_msg = f" ⚠ Slop warnings: {', '.join(slop_names)} — run unslop_fix to clean."

        return FrontendCreateFileOutput(
            success=True,
            file_path=str(file_path),
            bytes_written=len(encoded),
            slop_findings=slop,
            message=f"Written {len(encoded):,} bytes to {file_path.name}.{slop_msg}",
        )


# ==============================================================================
# 3. FRONTEND QUALITY SCORE BLOCK
# ==============================================================================

class FrontendQualityScoreInput(BlockInput):
    file_paths: list[str] = Field(
        description="List of absolute paths to frontend files to audit (HTML, CSS, JS).",
    )
    project_name: str = Field(
        default="",
        description="Optional project name for the report header.",
    )


class FrontendQualityScoreOutput(BlockOutput):
    score: int = Field(default=0, description="Overall quality score out of 100.")
    grade: str = Field(default="", description="Letter grade: A (90-100), B (75-89), C (60-74), D (<60).")
    dimension_scores: dict[str, int] = Field(
        default_factory=dict,
        description="Per-dimension scores: tokens, density, states, accessibility, slop_free, responsive.",
    )
    findings: list[str] = Field(
        default_factory=list,
        description="List of specific findings (issues and passes).",
    )
    report: str = Field(default="", description="Full formatted quality report.")


@register_block
class FrontendQualityScoreBlock(Block):
    id: ClassVar[str] = "frontend_quality_score"
    name: ClassVar[str] = "Frontend Quality Score (100-Point Rubric)"
    description: ClassVar[str] = (
        "Runs the FRONTEND_PLAN.md 100-point quality rubric against a set of frontend files. "
        "Checks: tokens usage, data density, all-states implementation, accessibility baseline, "
        "slop-free patterns, and responsive layout. Returns score, grade, and actionable findings."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = FrontendQualityScoreInput
    output_schema: ClassVar[Type[BlockOutput]] = FrontendQualityScoreOutput

    async def run(self, input_data: FrontendQualityScoreInput) -> FrontendQualityScoreOutput:
        all_content = ""
        findings: list[str] = []
        file_errors: list[str] = []

        for fp in input_data.file_paths:
            try:
                content = Path(fp).read_text(encoding="utf-8", errors="replace")
                all_content += f"\n/* === {Path(fp).name} === */\n" + content
            except Exception as exc:
                file_errors.append(f"Could not read {fp}: {exc}")

        if file_errors:
            for e in file_errors:
                findings.append(f"⚠ {e}")

        # --- Dimension 1: Design Tokens (20pts) ---
        tokens_score = 0
        has_css_vars = bool(re.search(r"--[\w-]+:\s*[^;]+;", all_content))
        uses_vars = bool(re.search(r"var\(--[\w-]+\)", all_content))
        raw_hex_count = len(re.findall(r"#[0-9a-fA-F]{3,8}\b", all_content))

        if has_css_vars:
            tokens_score += 10
            findings.append("✓ CSS custom properties (design tokens) defined")
        else:
            findings.append("✗ No CSS custom properties found — write tokens.css first")
        if uses_vars:
            tokens_score += 7
            findings.append("✓ var() token usage found in styles")
        if raw_hex_count < 5:
            tokens_score += 3
            findings.append(f"✓ Minimal raw hex ({raw_hex_count} occurrences)")
        else:
            findings.append(f"✗ {raw_hex_count} raw hex values found — use tokens instead")

        # --- Dimension 2: Data Density (20pts) ---
        density_score = 0
        has_table = bool(re.search(r"<table|<tr|\.table|data-row|grid.*template", all_content, re.I))
        has_realistic_data = bool(re.search(r"\b(2024|2025|2026|2027|usr_|PO-|INV-|#[A-Z]{2}\d{4,})\b", all_content))
        has_status_badge = bool(re.search(r"badge|status|pill.*(?:pending|active|failed|success)", all_content, re.I))
        no_lorem = not bool(re.search(r"Lorem ipsum|John Doe|Jane Doe|Acme Inc", all_content))

        if has_table:
            density_score += 7
            findings.append("✓ Table/grid structure found (dense data layout)")
        else:
            findings.append("✗ No table structure — use tables as the main data primitive")
        if has_realistic_data:
            density_score += 7
            findings.append("✓ Realistic seed data detected (IDs, timestamps)")
        else:
            findings.append("✗ No realistic data found — seed with 8–20 real-looking rows")
        if has_status_badge:
            density_score += 3
            findings.append("✓ Status badges found")
        if no_lorem:
            density_score += 3
            findings.append("✓ No lorem ipsum / placeholder names")
        else:
            findings.append("✗ Placeholder content detected — remove all lorem ipsum")

        # --- Dimension 3: All States (20pts) ---
        states_score = 0
        states = {
            "loading": r"loading|skeleton|shimmer|spinner",
            "empty": r"empty[- ]state|no\s+(?:items|results|data)|nothing\s+here|yet\.",
            "error": r"error|failed|retry|something\s+went\s+wrong",
        }
        for state_name, pattern in states.items():
            if re.search(pattern, all_content, re.I):
                states_score += 6
                findings.append(f"✓ '{state_name}' state implemented")
            else:
                findings.append(f"✗ Missing '{state_name}' state — implement all 6 screen states")
        if states_score == 18:
            states_score = 20  # bonus for all 3 detected

        # --- Dimension 4: Accessibility (15pts) ---
        a11y_score = 0
        has_aria = bool(re.search(r"aria-label|aria-describedby|role=", all_content))
        has_label_for = bool(re.search(r"<label\s+for=|htmlFor=", all_content, re.I))
        has_focus = bool(re.search(r":focus|focus-visible|outline:", all_content))

        if has_aria:
            a11y_score += 5
            findings.append("✓ ARIA attributes found")
        else:
            findings.append("✗ No ARIA attributes — add aria-label to icon-only buttons")
        if has_label_for:
            a11y_score += 5
            findings.append("✓ Label-for associations found")
        else:
            findings.append("✗ No <label for=> found — every input needs a label")
        if has_focus:
            a11y_score += 5
            findings.append("✓ Focus styles found")
        else:
            findings.append("✗ No focus styles — add visible focus ring (--accent, 2px)")

        # --- Dimension 5: Slop-Free (15pts) ---
        slop_findings = _scan_slop(all_content, "all_files")
        slop_count = len(slop_findings)
        slop_score = max(0, 15 - slop_count * 3)
        if slop_count == 0:
            findings.append("✓ Zero slop patterns detected")
        else:
            for sf in slop_findings:
                findings.append(f"✗ SLOP [{sf['type']}]: '{sf['first_match']}' ({sf['count']}×)")

        # --- Dimension 6: Responsive (10pts) ---
        responsive_score = 0
        has_media_query = bool(re.search(r"@media\s*\(", all_content))
        has_mobile_bp = bool(re.search(r"@media.*(?:390|375|480|max-width:\s*[34]\d{2}px)", all_content))
        if has_media_query:
            responsive_score += 5
            findings.append("✓ Media queries found")
        else:
            findings.append("✗ No media queries — implement mobile breakpoints (390px, 768px, 1440px)")
        if has_mobile_bp:
            responsive_score += 5
            findings.append("✓ Mobile breakpoint (≤480px) found")
        else:
            findings.append("✗ No mobile breakpoint — add @media (max-width: 390px)")

        total = tokens_score + density_score + states_score + a11y_score + slop_score + responsive_score
        if total >= 90:
            grade = "A"
        elif total >= 75:
            grade = "B"
        elif total >= 60:
            grade = "C"
        else:
            grade = "D"

        project_label = input_data.project_name or "Frontend"
        report_lines = [
            f"# {project_label} — Quality Score: {total}/100 (Grade {grade})",
            "",
            "| Dimension | Score | Max |",
            "|-----------|------:|----:|",
            f"| Design Tokens | {tokens_score} | 20 |",
            f"| Data Density | {density_score} | 20 |",
            f"| All States | {states_score} | 20 |",
            f"| Accessibility | {a11y_score} | 15 |",
            f"| Slop-Free | {slop_score} | 15 |",
            f"| Responsive | {responsive_score} | 10 |",
            f"| **TOTAL** | **{total}** | **100** |",
            "",
            "## Findings",
        ] + [f"- {f}" for f in findings]

        return FrontendQualityScoreOutput(
            score=total,
            grade=grade,
            dimension_scores={
                "tokens": tokens_score,
                "density": density_score,
                "states": states_score,
                "accessibility": a11y_score,
                "slop_free": slop_score,
                "responsive": responsive_score,
            },
            findings=findings,
            report="\n".join(report_lines),
        )
