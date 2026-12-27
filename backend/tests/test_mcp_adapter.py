"""Tests for Stage 8 — Model Context Protocol (MCP) Adapter & Tool Catalog.

Covers:
- Tool catalog capability mappings
- Listing tools via tools/list
- Policy enforcement on tools/call (CapabilityDeniedError if missing)
- Tool execution with valid capabilities
- Unknown tool handling (MCPToolNotFoundError)
"""
from __future__ import annotations

import pytest

from app.mcp import MCPToolNotFoundError, TOOL_CATALOG, handle_mcp_request
from app.services.agent_tasks.schemas import TaskRequest
from app.services.capability_policy import Capability, CapabilityDeniedError


def test_mcp_tool_catalog_all_have_capability():
    """Every registered MCP tool must have an explicit Capability enum attached."""
    assert len(TOOL_CATALOG) >= 4
    for name, spec in TOOL_CATALOG.items():
        assert isinstance(spec.capability, Capability), f"Tool {name} missing valid Capability enum"


@pytest.mark.asyncio
async def test_mcp_list_tools_returns_catalog():
    """tools/list returns standard MCP schema containing all available tools."""
    task = TaskRequest(project_id="p", agent_id="researcher", objective="list tools")
    res = await handle_mcp_request("tools/list", {}, task)
    assert "tools" in res
    assert len(res["tools"]) == len(TOOL_CATALOG)
    tool_names = [t["name"] for t in res["tools"]]
    assert "search_web" in tool_names
    assert "read_file" in tool_names


@pytest.mark.asyncio
async def test_mcp_call_without_capability_raises():
    """tools/call raises CapabilityDeniedError if the task has not been granted the tool's capability."""
    task = TaskRequest(
        project_id="p",
        agent_id="researcher",
        objective="read file",
        allowed_capabilities=["network.fetch"],  # missing filesystem.read
    )
    with pytest.raises(CapabilityDeniedError):
        await handle_mcp_request(
            "tools/call",
            {"name": "read_file", "arguments": {"path": "main.py"}},
            task,
        )


@pytest.mark.asyncio
async def test_mcp_call_with_correct_capability_succeeds():
    """tools/call succeeds when task has explicitly declared capability."""
    task = TaskRequest(
        project_id="p",
        agent_id="researcher",
        objective="search",
        allowed_capabilities=["network.fetch"],
    )
    res = await handle_mcp_request(
        "tools/call",
        {"name": "search_web", "arguments": {"query": "FastAPI async SQLite"}},
        task,
    )
    assert res["isError"] is False
    assert len(res["content"]) >= 1
    assert "search_web" in res["content"][0]["text"]


@pytest.mark.asyncio
async def test_mcp_unknown_tool_raises():
    """tools/call with an unregistered tool name raises MCPToolNotFoundError."""
    task = TaskRequest(project_id="p", agent_id="researcher", objective="hack")
    with pytest.raises(MCPToolNotFoundError):
        await handle_mcp_request(
            "tools/call",
            {"name": "nonexistent_danger_tool", "arguments": {}},
            task,
        )

