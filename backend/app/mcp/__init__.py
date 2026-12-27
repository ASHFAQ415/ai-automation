"""Package init for MCP integration."""
from app.mcp.tool_catalog import TOOL_CATALOG, ToolSpec
from app.mcp.adapter import (
    MCPToolNotFoundError,
    handle_mcp_request,
)

__all__ = [
    "TOOL_CATALOG",
    "ToolSpec",
    "MCPToolNotFoundError",
    "handle_mcp_request",
]

