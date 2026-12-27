"""Model Context Protocol (MCP) JSON-RPC protocol adapter with capability policy checks."""
from __future__ import annotations

import logging
from typing import Any

from app.mcp.tool_catalog import TOOL_CATALOG, ToolSpec
from app.services.agent_tasks.schemas import TaskRequest
from app.services.capability_policy import check_capability

logger = logging.getLogger("mcp.adapter")


class MCPToolNotFoundError(KeyError):
    """Raised when an unrecognized MCP tool is requested."""
    pass


async def handle_mcp_request(
    method: str,
    params: dict[str, Any] | None,
    task: TaskRequest,
    approval_token: str | None = None,
) -> dict[str, Any]:
    """
    Handle an MCP JSON-RPC tool interaction.

    Supported methods:
    - tools/list: Returns MCP-compliant list of registered tools.
    - tools/call: Validates task capability permissions and executes the tool.
    """
    params = params or {}

    if method == "tools/list":
        tools_list = [
            {
                "name": spec.name,
                "description": spec.description,
                "inputSchema": spec.input_schema,
                "capability": spec.capability.value,
            }
            for spec in TOOL_CATALOG.values()
        ]
        return {"tools": tools_list}

    if method == "tools/call":
        tool_name = params.get("name")
        if not tool_name or tool_name not in TOOL_CATALOG:
            raise MCPToolNotFoundError(f"Unknown MCP tool: {tool_name}")

        tool_spec: ToolSpec = TOOL_CATALOG[tool_name]
        tool_arguments = params.get("arguments", {})

        # Deterministic capability check: task must be granted this capability
        check_capability(task, tool_spec.capability, approval_token=approval_token)

        logger.info("Executing MCP tool '%s' for task %s", tool_name, task.task_id)
        execution_result = tool_spec.execute(tool_arguments)
        return {
            "content": [
                {
                    "type": "text",
                    "text": str(execution_result),
                }
            ],
            "isError": False,
        }

    raise NotImplementedError(f"Unsupported MCP method: {method}")

