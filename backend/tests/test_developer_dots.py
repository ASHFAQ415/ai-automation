"""Verification Test Suite for Autonomous Developer Dots Swarm.

Verifies:
- Autonomous GitHub Developer (GitDevDot)
- AI Codebase Investigator (InvestigatorDot)
- Autonomous Testing Agent (TestingDot)
- Multi-Agent DevOps Engineer (DevOpsDot)
- Self-Improving Developer Agent (SelfImprovingDot)
- Routing, blocks registration, and execution
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch
import pytest

from app.blocks._base import BlockRegistry
from app.blocks.developer_blocks import (
    CodeSearchBlock,
    CodeSearchInput,
    GitOpsBlock,
    GitOpsInput,
    ReadCodeFileBlock,
    ReadCodeFileInput,
    RunAutomatedTestsBlock,
    RunAutomatedTestsInput,
    SecurityScanBlock,
    SecurityScanInput,
    SelfImproveBlock,
    SelfImproveInput,
)
from app.database import init_db
from app.services.dots_engine import (
    DOTS,
    classify_intent,
)


def test_developer_dots_specifications():
    """Verify all 5 autonomous developer Dots are registered with blocks and personas."""
    expected_dev_dots = ["github_dev", "investigator", "tester", "devops", "self_improving"]
    for dot_id in expected_dev_dots:
        assert dot_id in DOTS, f"Dot '{dot_id}' must be registered in DOTS"
        dot = DOTS[dot_id]
        assert len(dot.persona) > 20
        assert len(dot.block_ids) > 0
        for block_id in dot.block_ids:
            assert BlockRegistry.get(block_id) is not None, f"Block '{block_id}' must be in BlockRegistry"


@pytest.mark.asyncio
async def test_developer_dots_fast_path_routing():
    """Verify natural language prompts route accurately to developer Dots."""
    routing_eval = [
        ("Git commit these updates with message 'feat: add mcp'", "github_dev"),
        ("Create a git branch for the payment upgrade", "github_dev"),
        ("Investigate where the database session is created in the codebase", "investigator"),
        ("Search codebase to find symbol BlockRegistry", "investigator"),
        ("Run automated pytest on the tests directory", "tester"),
        ("Run tests to check if any regression happened", "tester"),
        ("Inspect devops dockerfile and github action workflow file", "devops"),
        ("Run a security scan to check for hardcoded secrets", "devops"),
        ("Self-improve and heal code in this module", "self_improving"),
        ("Auto-heal this failing parser and learn skill", "self_improving"),
        ("Try solving any github repo issues", "self_improving"),
        ("trying solving any github repo issues", "self_improving"),
        ("Check git status and commit staged files", "github_dev"),
        ("Fix bug in the authentication handler", "self_improving"),
    ]

    for prompt, expected_domain in routing_eval:
        result = await classify_intent(prompt)
        assert result == expected_domain, f"Prompt '{prompt}' classified as '{result}', expected '{expected_domain}'"
        assert result != "lead", f"Developer prompt '{prompt}' must never route to 'lead'!"


@pytest.mark.asyncio
async def test_codebase_investigator_blocks():
    """Verify CodeSearchBlock and ReadCodeFileBlock inspect files accurately."""
    search_block = CodeSearchBlock()
    read_block = ReadCodeFileBlock()

    # Search for known symbol in backend
    search_res = await search_block.run(CodeSearchInput(query="BlockRegistry", path_filter="backend/app", max_results=5))
    assert search_res.total_matches > 0
    assert any("BlockRegistry" in m["content"] for m in search_res.matches)

    # Read the file
    first_match_file = search_res.matches[0]["file"]
    read_res = await read_block.run(ReadCodeFileInput(file_path=first_match_file, start_line=1, end_line=30))
    assert read_res.total_lines > 0
    assert read_res.lines_shown > 0
    assert "1:" in read_res.content


@pytest.mark.asyncio
async def test_git_ops_block():
    """Verify GitOpsBlock executes safe git commands within the workspace."""
    git_block = GitOpsBlock()

    # git status
    res = await git_block.run(GitOpsInput(command="status"))
    assert res.success is True
    assert "branch" in res.output.lower() or "commits" in res.output.lower()

    # Disallowed command rejected
    with pytest.raises(ValueError) as exc:
        await git_block.run(GitOpsInput(command="push"))
    assert "not permitted" in str(exc.value)


@pytest.mark.asyncio
async def test_run_automated_tests_block():
    """Verify RunAutomatedTestsBlock executes pytest and parses structured counts."""
    test_block = RunAutomatedTestsBlock()
    res = await test_block.run(RunAutomatedTestsInput(test_path="tests/test_database.py"))
    assert res.success is True
    assert res.passed >= 2
    assert res.failed == 0
    assert res.duration_s > 0


@pytest.mark.asyncio
async def test_security_scan_block():
    """Verify SecurityScanBlock checks AST and secrets."""
    scan_block = SecurityScanBlock()
    res = await scan_block.run(SecurityScanInput(target_path="backend/app/blocks"))
    assert res.compliant is True
    assert len(res.checks_performed) >= 3


@pytest.mark.asyncio
async def test_self_improving_developer_block():
    """Verify SelfImproveBlock patches a target file and records learning."""
    await init_db()

    workspace_root = Path(__file__).resolve().parent.parent.parent
    scratch_file = workspace_root / "backend" / "tests" / "temp_scratch_improve.py"
    scratch_file.write_text("# Initial code\ndef compute():\n    return 42\n", encoding="utf-8")
    rel_path = "backend/tests/temp_scratch_improve.py"

    try:
        # Mock LLM returning corrected python code
        mock_corrected = "```python\ndef compute():\n    return 100\n```"
        with patch("app.blocks.developer_blocks.call_llm", new=AsyncMock(return_value=mock_corrected)):
            block = SelfImproveBlock()
            res = await block.run(SelfImproveInput(target_file=rel_path, task_goal="Set compute return value to 100"))
            assert res.success is True
            assert res.patch_applied is True
            assert "lesson_learned" in res.model_dump()
            assert "return 100" in scratch_file.read_text(encoding="utf-8")
    finally:
        scratch_file.unlink(missing_ok=True)
