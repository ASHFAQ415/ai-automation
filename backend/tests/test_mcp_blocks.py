"""Verification Test Suite for Phase 6: MCP Tool Discovery and Block Adapter.

Verifies:
- Dynamic Pydantic schema compilation from MCP JSON schemas
- Strict validation of required and optional properties
- Wrapping of external MCP tools into typed MCPToolBlock instances
- Discovery and registration into BlockRegistry
- Execution through BlockRegistry and integration into BlockDAG
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any
import pytest
from pydantic import ValidationError

from app.blocks._base import BlockRegistry, SideEffect
from app.blocks.mcp_blocks import (
    MCPDiscoveryService,
    create_pydantic_schema_from_mcp_json,
)
from app.graph.dag_engine import BlockDAG


def test_dynamic_pydantic_schema_generation():
    """Verify JSON schema properties compile into a strict Pydantic model."""
    mcp_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search keyword"},
            "limit": {"type": "integer", "description": "Max results", "default": 5},
            "is_verified": {"type": "boolean", "description": "Verification flag"},
        },
        "required": ["query"],
    }

    Model = create_pydantic_schema_from_mcp_json("SearchInputModel", mcp_schema)

    # 1. Valid input
    inst = Model(query="artificial intelligence", limit=10, is_verified=True)
    assert inst.query == "artificial intelligence"
    assert inst.limit == 10
    assert inst.is_verified is True

    # 2. Missing required field raises ValidationError
    with pytest.raises(ValidationError):
        Model(limit=5)

    # 3. Defaults applied
    inst_default = Model(query="langgraph")
    assert inst_default.limit == 5
    assert inst_default.is_verified is None


@pytest.mark.asyncio
async def test_mcp_tool_block_execution():
    """Verify an MCPToolBlock executes underlying handler and formats output."""
    mcp_schema = {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Snippet to lint"},
        },
        "required": ["code"],
    }

    async def mock_linter(args: dict[str, Any]):
        return {"clean": True, "lines_checked": len(args["code"].splitlines())}

    block = MCPDiscoveryService.register_tool(
        name="code_linter",
        description="Inspects and lints code snippets",
        input_schema=mcp_schema,
        executor=mock_linter,
        server_name="linter_svr",
        side_effect=SideEffect.READ,
    )

    assert block.id == "mcp_linter_svr_code_linter"
    assert BlockRegistry.get(block.id) is not None

    # Execute through BlockRegistry
    result = await BlockRegistry.execute(block.id, {"code": "def hello():\n    return 'world'"})
    assert result.status.value == "completed"
    assert result.output["clean"] is True
    assert result.output["lines_checked"] == 2


def test_mcp_discovery_from_config():
    """Verify MCP tools can be auto-discovered from an mcp_config.json file."""
    config_data = {
        "mcpServers": {
            "browser": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-puppeteer"],
                "tools": [
                    {
                        "name": "navigate",
                        "description": "Navigate to URL",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"url": {"type": "string"}},
                            "required": ["url"],
                        },
                    },
                    {
                        "name": "click",
                        "description": "Click element by selector",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"selector": {"type": "string"}},
                            "required": ["selector"],
                        },
                    },
                ],
            }
        }
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(config_data, f)
        cfg_path = f.name

    try:
        loaded = MCPDiscoveryService.load_from_config(cfg_path)
        assert len(loaded) == 2

        nav_block = BlockRegistry.get("mcp_browser_navigate")
        assert nav_block is not None
        assert "url" in nav_block.input_schema.model_fields

        click_block = BlockRegistry.get("mcp_browser_click")
        assert click_block is not None
        assert "selector" in click_block.input_schema.model_fields
    finally:
        Path(cfg_path).unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_mcp_tool_in_block_dag():
    """Verify an MCP tool can be chained in a BlockDAG pipeline."""
    # Register an MCP tool
    MCPDiscoveryService.register_tool(
        name="sentiment_analyzer",
        description="Analyzes sentiment of text",
        input_schema={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        executor=lambda args: {"sentiment": "POSITIVE", "confidence": 0.98},
        server_name="nlp",
    )

    dag = BlockDAG(dag_id="mcp_dag_pipeline")
    dag.add_node("mcp_nlp", block="mcp_nlp_sentiment_analyzer", default_inputs={"text": "Hermes is fast!"})

    result = await dag.execute()
    assert result.status == "COMPLETED"
    assert result.node_results["mcp_nlp"]["sentiment"] == "POSITIVE"
