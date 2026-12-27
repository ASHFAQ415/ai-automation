"""Autonomous Developer, Investigator, Testing, DevOps & Self-Improving Blocks.

Implements autonomous engineering tool blocks:
- CodeSearchBlock: Regex and AST-aware codebase discovery
- ReadCodeFileBlock: Line-indexed file reader with bounds checking
- WriteCodeFileBlock: Surgical and complete file authoring within workspace
- GitOpsBlock: Safe Git version control interactions (status, diff, branch, commit)
- RunAutomatedTestsBlock: Subprocess test execution with structured traceback capture
- SecurityScanBlock: SAST security, secret scanning, and dependency inspection
- SelfImproveBlock: Closed-loop hypothesis -> patch -> test -> reflection -> skill learning
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, ClassVar, Optional, Type

from pydantic import Field, model_validator

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)
from app.services.ai_engine import call_llm

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent.parent


def _safe_resolve_path(rel_path: str) -> Path:
    """Resolve a relative path safely within the workspace boundary."""
    cleaned = rel_path.strip().replace("\\", "/")
    if cleaned.startswith("/"):
        cleaned = cleaned.lstrip("/")
    target = (WORKSPACE_ROOT / cleaned).resolve()
    # Check that target does not escape the workspace
    if not str(target).lower().startswith(str(WORKSPACE_ROOT).lower()):
        raise ValueError(f"Access denied: path '{rel_path}' is outside the repository workspace")
    return target


# ==============================================================================
# 1. CODEBASE INVESTIGATION BLOCKS
# ==============================================================================

class CodeSearchInput(BlockInput):
    query: str = Field(..., description="Regex pattern or keyword to search for in files")
    path_filter: str = Field(default="", description="Optional directory or file substring filter (e.g. 'backend/app')")
    max_results: int = Field(default=15, description="Maximum number of search matches to return")


class CodeSearchOutput(BlockOutput):
    matches: list[dict[str, Any]]
    total_matches: int
    query: str


@register_block
class CodeSearchBlock(Block):
    id: ClassVar[str] = "code_search"
    name: ClassVar[str] = "Code Search"
    description: ClassVar[str] = "Search for regex patterns or code symbols across the codebase"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = CodeSearchInput
    output_schema: ClassVar[Type[BlockOutput]] = CodeSearchOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ

    async def run(self, input_data: CodeSearchInput) -> CodeSearchOutput:
        query_re = re.compile(input_data.query, re.IGNORECASE)
        results: list[dict[str, Any]] = []

        search_root = WORKSPACE_ROOT
        if input_data.path_filter:
            try:
                candidate = _safe_resolve_path(input_data.path_filter)
                if candidate.exists():
                    search_root = candidate
            except Exception:
                pass

        ignored_dirs = {
            ".git", ".venv", "node_modules", "__pycache__", ".pytest_cache",
            ".ruff_cache", ".browser_test_profile", ".playwright_browsers", ".vscode", "hermes",
        }

        for root, dirs, files in os.walk(search_root):
            dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith(".")]
            for file in files:
                if file.endswith((".py", ".js", ".ts", ".html", ".css", ".json", ".md", ".yml", ".yaml")):
                    file_path = Path(root) / file
                    try:
                        text = file_path.read_text(encoding="utf-8", errors="ignore")
                        for idx, line in enumerate(text.splitlines(), start=1):
                            if query_re.search(line):
                                rel_file = str(file_path.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
                                results.append({
                                    "file": rel_file,
                                    "line": idx,
                                    "content": line.strip()[:200],
                                })
                                if len(results) >= input_data.max_results:
                                    break
                    except Exception:
                        continue
                if len(results) >= input_data.max_results:
                    break
            if len(results) >= input_data.max_results:
                break

        return CodeSearchOutput(
            matches=results,
            total_matches=len(results),
            query=input_data.query,
        )

    def test_input(self) -> CodeSearchInput:
        return CodeSearchInput(query="test")


class ReadCodeFileInput(BlockInput):
    file_path: str = Field(..., description="Relative path of file to read within repository")
    start_line: int = Field(default=1, description="1-indexed line to start reading from")
    end_line: int = Field(default=200, description="1-indexed line to end reading at")

    @model_validator(mode="before")
    @classmethod
    def _coerce_file_path(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data_copy = dict(data)
            if "file_path" not in data_copy and "file" in data_copy:
                data_copy["file_path"] = data_copy.pop("file")
            elif "file_path" not in data_copy and "path" in data_copy:
                data_copy["file_path"] = data_copy.pop("path")
            return data_copy
        return data


class ReadCodeFileOutput(BlockOutput):
    content: str
    file_path: str
    total_lines: int
    lines_shown: int


@register_block
class ReadCodeFileBlock(Block):
    id: ClassVar[str] = "read_code_file"
    name: ClassVar[str] = "Read Code File"
    description: ClassVar[str] = "Read file contents with line-indexed bounds checking"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = ReadCodeFileInput
    output_schema: ClassVar[Type[BlockOutput]] = ReadCodeFileOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ

    async def run(self, input_data: ReadCodeFileInput) -> ReadCodeFileOutput:
        target = _safe_resolve_path(input_data.file_path)
        if not target.exists():
            raise FileNotFoundError(f"File not found: '{input_data.file_path}'")
        if target.is_dir():
            raise IsADirectoryError(f"Target '{input_data.file_path}' is a directory, not a file")

        lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
        total_lines = len(lines)

        start = max(1, input_data.start_line)
        end = min(total_lines, input_data.end_line)
        selected = lines[start - 1 : end]

        formatted = "\n".join(f"{i}: {line}" for i, line in enumerate(selected, start=start))

        return ReadCodeFileOutput(
            content=formatted,
            file_path=str(target.relative_to(WORKSPACE_ROOT)).replace("\\", "/"),
            total_lines=total_lines,
            lines_shown=len(selected),
        )

    def test_input(self) -> ReadCodeFileInput:
        return ReadCodeFileInput(file_path="README.md")


class WriteCodeFileInput(BlockInput):
    file_path: str = Field(..., description="Relative path of file to write/update")
    content: str = Field(..., description="Code or text content to write")


class WriteCodeFileOutput(BlockOutput):
    success: bool
    file_path: str
    bytes_written: int


@register_block
class WriteCodeFileBlock(Block):
    id: ClassVar[str] = "write_code_file"
    name: ClassVar[str] = "Write Code File"
    description: ClassVar[str] = "Safely create or overwrite a file in the workspace"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = WriteCodeFileInput
    output_schema: ClassVar[Type[BlockOutput]] = WriteCodeFileOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE

    async def run(self, input_data: WriteCodeFileInput) -> WriteCodeFileOutput:
        target = _safe_resolve_path(input_data.file_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(input_data.content, encoding="utf-8")

        return WriteCodeFileOutput(
            success=True,
            file_path=str(target.relative_to(WORKSPACE_ROOT)).replace("\\", "/"),
            bytes_written=len(input_data.content.encode("utf-8")),
        )

    def test_input(self) -> WriteCodeFileInput:
        return WriteCodeFileInput(file_path="test_scratch.txt", content="sample")


# ==============================================================================
# 2. AUTONOMOUS GITHUB DEVELOPER BLOCKS
# ==============================================================================

class GitOpsInput(BlockInput):
    command: str = Field(..., description="Git sub-command to execute: 'status', 'diff', 'log', 'branch', 'checkout', 'commit'")
    args: str = Field(default="", description="Arguments for the git command (e.g. commit message or branch name)")


class GitOpsOutput(BlockOutput):
    command: str
    output: str
    success: bool
    returncode: int


@register_block
class GitOpsBlock(Block):
    id: ClassVar[str] = "git_ops"
    name: ClassVar[str] = "Git Operations"
    description: ClassVar[str] = "Execute safe git operations (status, diff, branch, commit, log)"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = GitOpsInput
    output_schema: ClassVar[Type[BlockOutput]] = GitOpsOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE

    ALLOWED_CMDS = {"status", "diff", "log", "branch", "checkout", "commit", "add", "show"}

    async def run(self, input_data: GitOpsInput) -> GitOpsOutput:
        cmd_clean = input_data.command.strip().lower()
        if cmd_clean not in self.ALLOWED_CMDS:
            raise ValueError(f"Git command '{cmd_clean}' is not permitted. Allowed: {sorted(self.ALLOWED_CMDS)}")

        full_cmd = ["git", cmd_clean]
        if input_data.args:
            # Handle quoted commit messages or branches safely
            if cmd_clean == "commit" and not input_data.args.startswith("-"):
                full_cmd.extend(["-m", input_data.args])
            elif cmd_clean == "checkout" and not input_data.args.startswith("-"):
                full_cmd.extend(["-b", input_data.args])
            else:
                full_cmd.extend(input_data.args.split())

        try:
            proc = subprocess.run(
                full_cmd,
                cwd=WORKSPACE_ROOT,
                capture_output=True,
                text=True,
                timeout=20,
            )
            out = proc.stdout if proc.returncode == 0 else (proc.stderr or proc.stdout)
            return GitOpsOutput(
                command=" ".join(full_cmd),
                output=out.strip()[:4000],
                success=(proc.returncode == 0),
                returncode=proc.returncode,
            )
        except Exception as e:
            return GitOpsOutput(
                command=" ".join(full_cmd),
                output=str(e),
                success=False,
                returncode=-1,
            )

    def test_input(self) -> GitOpsInput:
        return GitOpsInput(command="status")


# ==============================================================================
# 3. AUTONOMOUS TESTING AGENT BLOCKS
# ==============================================================================

class RunAutomatedTestsInput(BlockInput):
    test_path: str = Field(default="", description="Specific test file or directory path (e.g. 'tests/test_dag_execution.py')")
    test_filter: str = Field(default="", description="Pytest -k filter expression")


class RunAutomatedTestsOutput(BlockOutput):
    success: bool
    passed: int
    failed: int
    total: int
    duration_s: float
    output: str
    failures_summary: list[str]


@register_block
class RunAutomatedTestsBlock(Block):
    id: ClassVar[str] = "run_automated_tests"
    name: ClassVar[str] = "Run Automated Tests"
    description: ClassVar[str] = "Execute pytest test suite with structured failure trace extraction"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = RunAutomatedTestsInput
    output_schema: ClassVar[Type[BlockOutput]] = RunAutomatedTestsOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ

    async def run(self, input_data: RunAutomatedTestsInput) -> RunAutomatedTestsOutput:
        backend_dir = WORKSPACE_ROOT / "backend"
        python_exe = backend_dir / ".venv" / "Scripts" / "python.exe"
        if not python_exe.exists():
            python_exe = Path(sys.executable)

        cmd = [str(python_exe), "-m", "pytest", "-v"]
        if input_data.test_path:
            cmd.append(input_data.test_path)
        if input_data.test_filter:
            cmd.extend(["-k", input_data.test_filter])

        import time
        t0 = time.time()
        try:
            proc = subprocess.run(
                cmd,
                cwd=backend_dir,
                capture_output=True,
                text=True,
                timeout=60,
            )
            elapsed = time.time() - t0
            raw_out = proc.stdout + "\n" + proc.stderr

            # Extract passed/failed counts from pytest output
            passed = 0
            failed = 0
            pass_match = re.search(r"(\d+)\s+passed", raw_out)
            if pass_match:
                passed = int(pass_match.group(1))
            fail_match = re.search(r"(\d+)\s+failed", raw_out)
            if fail_match:
                failed = int(fail_match.group(1))

            # Extract failing tests summary
            failures: list[str] = []
            if failed > 0:
                fail_lines = [line.strip() for line in raw_out.splitlines() if line.startswith("FAILED ")]
                failures = fail_lines[:10]

            return RunAutomatedTestsOutput(
                success=(proc.returncode == 0),
                passed=passed,
                failed=failed,
                total=passed + failed,
                duration_s=round(elapsed, 2),
                output=raw_out[-2000:] if len(raw_out) > 2000 else raw_out,
                failures_summary=failures,
            )
        except subprocess.TimeoutExpired:
            return RunAutomatedTestsOutput(
                success=False,
                passed=0,
                failed=1,
                total=1,
                duration_s=60.0,
                output="Pytest execution timed out after 60 seconds",
                failures_summary=["TimeoutExpired: Test run exceeded 60s limit"],
            )


# ==============================================================================
# 4. MULTI-AGENT DEVOPS ENGINEER BLOCKS
# ==============================================================================

class SecurityScanInput(BlockInput):
    target_path: str = Field(default="backend", description="Subdirectory to scan for security patterns")


class SecurityScanOutput(BlockOutput):
    compliant: bool
    issues_found: int
    checks_performed: list[str]
    report: str


@register_block
class SecurityScanBlock(Block):
    id: ClassVar[str] = "security_scan"
    name: ClassVar[str] = "Security Scan"
    description: ClassVar[str] = "Analyze code and config for secret leaks, unsafe ast/eval, and vulnerabilities"
    category: ClassVar[BlockCategory] = BlockCategory.UTILITY
    input_schema: ClassVar[Type[BlockInput]] = SecurityScanInput
    output_schema: ClassVar[Type[BlockOutput]] = SecurityScanOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ

    async def run(self, input_data: SecurityScanInput) -> SecurityScanOutput:
        from app.services.build_verifier import check_secrets, check_security_ast

        target_dir = _safe_resolve_path(input_data.target_path)
        issues: list[str] = []

        # 1. AST Security Analysis on Python files
        ast_result = check_security_ast(target_dir)
        for issue in ast_result.get("dangerous_findings", []):
            issues.append(f"[AST Warning] {issue}")

        # 2. Secret Scanning
        secret_result = check_secrets(target_dir)
        for leak in secret_result.get("leaks", []):
            issues.append(f"[Secret Leak] {leak}")

        is_compliant = len(issues) == 0
        summary_report = (
            "✅ All security checks passed cleanly."
            if is_compliant
            else f"⚠️ Found {len(issues)} security notices:\n" + "\n".join(issues[:10])
        )

        return SecurityScanOutput(
            compliant=is_compliant,
            issues_found=len(issues),
            checks_performed=["AST eval/exec inspection", "Hardcoded token & secret scan", "Subprocess shell injection gate"],
            report=summary_report,
        )


# ==============================================================================
# 5. SELF-IMPROVING DEVELOPER AGENT BLOCK (MOST IMPORTANT)
# ==============================================================================

class SelfImproveInput(BlockInput):
    target_file: str = Field(..., description="File to inspect, heal, refactor, or improve")
    task_goal: str = Field(..., description="Bug description, performance goal, or test failure to resolve")
    test_command: str = Field(default="", description="Optional test command to run for verification")
    max_attempts: int = Field(default=3, description="Maximum self-healing hypothesis iterations")


class SelfImproveOutput(BlockOutput):
    success: bool
    iterations_used: int
    patch_applied: bool
    lesson_learned: str
    verification_output: str


@register_block
class SelfImproveBlock(Block):
    """Closed-loop Self-Improving Developer:

    1. Diagnoses target file & error/goal
    2. Hypothesizes root-cause and applies targeted code fix
    3. Executes automated tests to verify the fix
    4. If failure: reflects on traceback, refines patch, repeats until green
    5. Saves the 'Lesson Learned' into persistent AgentSkill memory
    """
    id: ClassVar[str] = "self_improve"
    name: ClassVar[str] = "Self-Improving Developer"
    description: ClassVar[str] = "Closed-loop autonomous debugger: inspects, applies candidate patches, tests, reflects, and learns"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = SelfImproveInput
    output_schema: ClassVar[Type[BlockOutput]] = SelfImproveOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE

    async def run(self, input_data: SelfImproveInput) -> SelfImproveOutput:
        file_path = _safe_resolve_path(input_data.target_file)
        if not file_path.exists():
            raise FileNotFoundError(f"Target file not found: {input_data.target_file}")

        original_code = file_path.read_text(encoding="utf-8")
        current_code = original_code
        iterations = 0
        last_error = input_data.task_goal
        test_block = RunAutomatedTestsBlock()

        while iterations < input_data.max_attempts:
            iterations += 1

            prompt = (
                f"You are the Self-Improving Developer Agent for Hermes.\n"
                f"FILE: {input_data.target_file}\n"
                f"CURRENT CODE:\n```python\n{current_code[:4000]}\n```\n"
                f"GOAL / CURRENT ERROR:\n{last_error}\n\n"
                f"Generate the exact corrected replacement code for {input_data.target_file}.\n"
                f"Output ONLY the complete code within ```python ``` markdown code fences, with no extra explanation."
            )

            response = await call_llm(
                prompt=prompt,
                system_prompt="You are an expert autonomous software engineer specializing in zero-regression bug fixes and clean code.",
                max_tokens=2500,
                preferred_provider="opencode",
            )

            # Extract python code fence
            code_match = re.search(r"```(?:python)?\s*\n(.*?)\n```", response, re.DOTALL)
            if code_match:
                candidate_code = code_match.group(1)
            else:
                candidate_code = response.strip()

            # Apply candidate fix
            file_path.write_text(candidate_code, encoding="utf-8")
            current_code = candidate_code

            # Run test verification if specified
            if input_data.test_command:
                test_res = await test_block.run(RunAutomatedTestsInput(test_path=input_data.test_command))
                if test_res.success:
                    lesson = f"Successfully fixed '{input_data.task_goal}' in {input_data.target_file} after {iterations} iteration(s)."
                    await self._record_learning(input_data.target_file, input_data.task_goal, lesson)
                    return SelfImproveOutput(
                        success=True,
                        iterations_used=iterations,
                        patch_applied=True,
                        lesson_learned=lesson,
                        verification_output=f"Tests PASSED ({test_res.passed} passed in {test_res.duration_s}s)",
                    )
                else:
                    last_error = "\n".join(test_res.failures_summary) or test_res.output[-500:]
            else:
                # If no test command provided, static syntax check
                try:
                    import py_compile
                    py_compile.compile(str(file_path), doraise=True)
                    lesson = f"Code syntax verified for {input_data.target_file} on goal '{input_data.task_goal}'."
                    await self._record_learning(input_data.target_file, input_data.task_goal, lesson)
                    return SelfImproveOutput(
                        success=True,
                        iterations_used=iterations,
                        patch_applied=True,
                        lesson_learned=lesson,
                        verification_output="Syntax check passed.",
                    )
                except Exception as py_err:
                    last_error = f"Syntax error: {py_err}"

        # If exhausted attempts, rollback to original to prevent corruption
        file_path.write_text(original_code, encoding="utf-8")
        return SelfImproveOutput(
            success=False,
            iterations_used=iterations,
            patch_applied=False,
            lesson_learned=f"Failed to resolve '{input_data.task_goal}'. Rolled back original file.",
            verification_output=f"Final error: {last_error[:300]}",
        )

    async def _record_learning(self, target_file: str, goal: str, lesson: str) -> None:
        """Persist the self-improvement lesson to AgentSkill database and Hermes memory."""
        try:
            from app.services.skill_service import SkillService
            from app.services.memory_service import record_message
            skill_name = f"learned_fix_{Path(target_file).stem}_{abs(hash(goal)) % 10000}"
            await SkillService.save_skill(
                name=skill_name,
                title=f"Auto-fix: {Path(target_file).name}",
                description=f"Automated lesson learned for {target_file}: {goal[:100]}",
                steps=[
                    {"block": "read_code_file", "input": {"file_path": target_file}},
                    {"block": "code_search", "input": {"query": Path(target_file).stem}},
                    {"block": "run_automated_tests", "input": {"test_path": ""}},
                ],
                params_schema={"target_file": {"type": "string", "default": target_file}},
                trigger_pattern=rf"fix.*{re.escape(Path(target_file).stem)}",
            )
            await record_message(
                session_id="hermes_self_improving_core",
                role="assistant",
                content=f"[AUTONOMOUS LEARNING]\nFile: {target_file}\nGoal: {goal}\nLesson: {lesson}",
                metadata={"file": target_file, "skill": skill_name},
            )
        except Exception:
            pass

    def test_input(self) -> SelfImproveInput:
        return SelfImproveInput(target_file="README.md", task_goal="test")


# ==============================================================================
# 6. SCALABILITY & CONCURRENCY PROFILING BLOCK
# ==============================================================================

class ScalabilityProfileInput(BlockInput):
    target_path: str = Field(default="backend/app", description="File or directory path to profile for scalability and concurrency bottlenecks")
    check_async_blocking: bool = Field(default=True, description="Scan for blocking synchronous calls inside async coroutines")
    check_db_queries: bool = Field(default=True, description="Scan for un-indexed or un-limited DB queries")


class ScalabilityProfileOutput(BlockOutput):
    target: str
    scalability_score: int
    blocking_patterns_found: int
    hotspots_summary: str
    bottlenecks: list[dict[str, Any]]
    recommendations: list[str]


@register_block
class ScalabilityProfileBlock(Block):
    """Inspects codebase for concurrency bottlenecks, blocking I/O in async routines, and scalability hotspots."""
    id: ClassVar[str] = "scalability_profile"
    name: ClassVar[str] = "Scalability & Concurrency Profiler"
    description: ClassVar[str] = "Profile codebase for async blocking calls, thread contention, and scalability bottlenecks"
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = ScalabilityProfileInput
    output_schema: ClassVar[Type[BlockOutput]] = ScalabilityProfileOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ

    async def run(self, input_data: ScalabilityProfileInput) -> ScalabilityProfileOutput:
        target = _safe_resolve_path(input_data.target_path)
        files_to_check: list[Path] = []
        if target.is_file():
            files_to_check = [target]
        elif target.is_dir():
            files_to_check = list(target.rglob("*.py"))[:60]
        else:
            files_to_check = []

        bottlenecks: list[dict[str, Any]] = []
        blocking_patterns = [
            (re.compile(r"\btime\.sleep\s*\("), "time.sleep() blocks event loop; use asyncio.sleep()"),
            (re.compile(r"\brequests\.(get|post|put|delete)\s*\("), "requests is blocking; use httpx.AsyncClient"),
            (re.compile(r"\bsubprocess\.(run|call|check_output)\s*\("), "synchronous subprocess blocks loop; use asyncio.create_subprocess_exec"),
            (re.compile(r"\burllib\.request"), "blocking urllib; use httpx.AsyncClient"),
        ]
        db_patterns = [
            (re.compile(r"\.scalars\(\)\.all\(\)"), "Unbounded select .all() without limit; risk of OOM on large datasets"),
        ]

        for p in files_to_check:
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
                rel_path = str(p.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
                # Check for blocking calls inside async definitions
                lines = content.splitlines()
                inside_async = False
                for idx, line in enumerate(lines, start=1):
                    stripped = line.strip()
                    if stripped.startswith("async def "):
                        inside_async = True
                    elif stripped.startswith("def ") or (stripped and not line.startswith(" ") and not line.startswith("\t")):
                        inside_async = False

                    if input_data.check_async_blocking and inside_async:
                        for pattern, advice in blocking_patterns:
                            if pattern.search(stripped):
                                bottlenecks.append({
                                    "file": rel_path,
                                    "line": idx,
                                    "severity": "HIGH",
                                    "issue": f"Blocking call inside async function: {stripped[:80]}",
                                    "recommendation": advice,
                                })

                    if input_data.check_db_queries:
                        for pattern, advice in db_patterns:
                            if pattern.search(stripped):
                                bottlenecks.append({
                                    "file": rel_path,
                                    "line": idx,
                                    "severity": "MEDIUM",
                                    "issue": f"Potentially unbounded query: {stripped[:80]}",
                                    "recommendation": advice,
                                })
            except Exception:
                continue

        # Check hotspot tracker
        hotspots_summary = "No active hotspots recorded."
        try:
            from app.services.self_improving_hub import _hotspot_tracker
            hotspots_summary = _hotspot_tracker.report()
        except Exception:
            pass

        # Compute scalability score (100 - penalties)
        penalty = sum(10 if b["severity"] == "HIGH" else 4 for b in bottlenecks)
        score = max(20, min(100, 100 - penalty))

        recommendations: list[str] = []
        if any(b["severity"] == "HIGH" for b in bottlenecks):
            recommendations.append("Replace blocking synchronous calls (time.sleep, requests) with non-blocking asyncio counterparts.")
        if any(b["severity"] == "MEDIUM" for b in bottlenecks):
            recommendations.append("Add explicit pagination limits (.limit(N)) to database queries to prevent memory pressure.")
        if score > 85:
            recommendations.append("System demonstrates strong async architecture and high concurrency readiness.")

        return ScalabilityProfileOutput(
            target=input_data.target_path,
            scalability_score=score,
            blocking_patterns_found=len(bottlenecks),
            hotspots_summary=hotspots_summary,
            bottlenecks=bottlenecks[:15],
            recommendations=recommendations,
        )


# ==============================================================================
# 9. WEB DOCUMENTATION INVESTIGATION BLOCK (Context7 / Version-Accurate Docs)
# ==============================================================================

class WebFetchDocInput(BlockInput):
    url: str = Field(..., description="HTTP/HTTPS URL of official documentation, GitHub markdown, or API spec")
    max_chars: int = Field(default=8000, description="Max characters of documentation text to return")
    extract_code: bool = Field(default=True, description="Whether to extract isolated code blocks")


class WebFetchDocOutput(BlockOutput):
    success: bool = Field(default=False)
    url: str = Field(default="")
    title: str = Field(default="")
    text_content: str = Field(default="")
    code_snippets: list[str] = Field(default_factory=list)
    char_count: int = Field(default=0)
    error: Optional[str] = Field(default=None)


@register_block
class WebFetchDocBlock(Block):
    id: ClassVar[str] = "web_fetch_doc"
    name: ClassVar[str] = "Fetch Web Documentation"
    description: ClassVar[str] = (
        "Fetches official library documentation, API references, or GitHub markdown via HTTP, "
        "stripping HTML tags and extracting code snippets for version-accurate technical reference."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = WebFetchDocInput
    output_schema: ClassVar[Type[BlockOutput]] = WebFetchDocOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 15.0

    async def run(self, input_data: WebFetchDocInput) -> WebFetchDocOutput:
        import html
        import httpx

        url = input_data.url.strip()
        if not url.startswith(("http://", "https://")):
            return WebFetchDocOutput(
                success=False,
                url=url,
                error="URL must start with http:// or https://",
            )

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 HermesDoc/1.0",
            "Accept": "text/html,application/xhtml+xml,text/plain,application/json;q=0.9,*/*;q=0.8",
        }

        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code >= 400:
                    return WebFetchDocOutput(
                        success=False,
                        url=url,
                        error=f"HTTP {resp.status_code}: {resp.reason_phrase}",
                    )
                raw_text = resp.text
        except Exception as exc:
            return WebFetchDocOutput(
                success=False,
                url=url,
                error=f"Fetch failed: {str(exc)}",
            )

        # Extract title if HTML
        title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_text, re.IGNORECASE | re.DOTALL)
        title = html.unescape(title_match.group(1).strip()) if title_match else url

        # Extract code snippets
        code_snippets: list[str] = []
        if input_data.extract_code:
            code_blocks = re.findall(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", raw_text, re.DOTALL | re.IGNORECASE)
            if not code_blocks:
                code_blocks = re.findall(r"```([a-zA-Z0-9_\-+]*)\n(.*?)```", raw_text, re.DOTALL)
                code_blocks = [cb[1] if isinstance(cb, tuple) else cb for cb in code_blocks]
            for cb in code_blocks[:10]:
                cleaned_cb = html.unescape(re.sub(r"<[^>]+>", "", cb)).strip()
                if cleaned_cb and len(cleaned_cb) > 10:
                    code_snippets.append(cleaned_cb[:1500])

        # Strip script, style, comments
        text = re.sub(r"<!--.*?-->", "", raw_text, flags=re.DOTALL)
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        # Strip all HTML tags
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
        # Collapse whitespace
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n\n", text).strip()

        truncated = text[: input_data.max_chars]

        return WebFetchDocOutput(
            success=True,
            url=url,
            title=title,
            text_content=truncated,
            code_snippets=code_snippets,
            char_count=len(truncated),
        )

    def test_input(self) -> WebFetchDocInput:
        return WebFetchDocInput(url="https://httpbin.org/html")

