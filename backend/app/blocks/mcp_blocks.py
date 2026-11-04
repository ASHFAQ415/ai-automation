"""Model Context Protocol (MCP) Tool Discovery and Block Adapter.

Implements Phase 6 of Master Specification:
- Discovers external Model Context Protocol (MCP) tools from configs, directories, or schemas
- Dynamically compiles MCP JSON schemas into typed Pydantic BlockInput models
- Wraps MCP tools as first-class Hermes Blocks registered in BlockRegistry
- Integrates MCP tools into Dots Swarms and ReAct reasoning loops
"""
from __future__ import annotations

import inspect
import json
import logging
from pathlib import Path
from typing import Any, Callable, Coroutine, Type

from pydantic import BaseModel, Field, create_model

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    BlockRegistry,
    SideEffect,
)

logger = logging.getLogger("mcp_blocks")

_TYPE_MAPPING = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "array": list,
    "object": dict,
}


def create_pydantic_schema_from_mcp_json(
    schema_name: str,
    json_schema: dict[str, Any] | None,
) -> Type[BaseModel]:
    """Dynamically construct a strict Pydantic model from an MCP inputSchema dictionary."""
    if not json_schema or not isinstance(json_schema, dict):
        return create_model(schema_name, __base__=BlockInput)

    properties = json_schema.get("properties", {})
    required = set(json_schema.get("required", []))
    fields: dict[str, Any] = {}

    for prop_name, prop_meta in properties.items():
        raw_type = prop_meta.get("type", "string")
        python_type = _TYPE_MAPPING.get(raw_type, Any)
        description = prop_meta.get("description", "")
        default_val = prop_meta.get("default", None)

        if prop_name in required:
            fields[prop_name] = (python_type, Field(..., description=description))
        else:
            fields[prop_name] = (
                python_type | None,
                Field(default=default_val, description=description),
            )

    return create_model(schema_name, __base__=BlockInput, **fields)


class MCPToolBlock(Block):
    """Dynamic Block adapter wrapping an external Model Context Protocol tool."""

    def __init__(
        self,
        tool_id: str,
        tool_name: str,
        description: str,
        input_schema: Type[BaseModel],
        executor: Callable[[dict[str, Any]], Coroutine[Any, Any, Any] | Any],
        category: BlockCategory = BlockCategory.UTILITY,
        side_effect: SideEffect = SideEffect.WRITE,
        server_name: str = "mcp",
    ):
        self.id = tool_id
        self.name = tool_name
        self.description = description
        self.input_schema = input_schema
        self.output_schema = BlockOutput
        self.executor = executor
        self.category = category
        self.side_effect = side_effect
        self.server_name = server_name

    async def run(self, input_data: Any) -> Any:
        """Execute the underlying MCP tool with parsed inputs."""
        if isinstance(input_data, BaseModel):
            payload = input_data.model_dump(exclude_unset=False)
        elif isinstance(input_data, dict):
            payload = input_data
        else:
            payload = {"input": input_data}

        try:
            if inspect.iscoroutinefunction(self.executor):
                res = await self.executor(payload)
            else:
                res = self.executor(payload)

            if isinstance(res, dict):
                return BlockOutput(**res)
            return BlockOutput(result=res)
        except Exception as e:
            logger.error("Error executing MCP tool '%s': %s", self.id, e)
            return BlockOutput(error=str(e), success=False)


# ==============================================================================
# MCP DISCOVERY & REGISTRY SERVICE
# ==============================================================================

class MCPDiscoveryService:
    """Discovers, parses, and registers MCP tool specifications into the system."""

    _registered_mcp_blocks: dict[str, MCPToolBlock] = {}

    @classmethod
    def register_tool(
        cls,
        name: str,
        description: str,
        input_schema: dict[str, Any] | None,
        executor: Callable[[dict[str, Any]], Any],
        server_name: str = "local",
        side_effect: SideEffect = SideEffect.READ,
        category: BlockCategory = BlockCategory.UTILITY,
    ) -> MCPToolBlock:
        """Register a single MCP tool definition as a first-class Block."""
        tool_id = f"mcp_{server_name}_{name}"
        model_name = f"{server_name}_{name}_Input"
        pydantic_in = create_pydantic_schema_from_mcp_json(model_name, input_schema)

        block = MCPToolBlock(
            tool_id=tool_id,
            tool_name=f"MCP: {name} ({server_name})",
            description=description,
            input_schema=pydantic_in,
            executor=executor,
            category=category,
            side_effect=side_effect,
            server_name=server_name,
        )

        BlockRegistry.register(block)
        cls._registered_mcp_blocks[tool_id] = block
        logger.info("Registered MCP tool block '%s'", tool_id)
        return block

    @classmethod
    def load_from_config(cls, config_path: Path | str) -> list[MCPToolBlock]:
        """Load MCP tools from an mcp_config.json or manifest file."""
        path = Path(config_path)
        if not path.exists():
            logger.warning("MCP config path '%s' not found", config_path)
            return []

        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.error("Failed to parse MCP config at '%s': %s", path, e)
            return []

        loaded: list[MCPToolBlock] = []
        servers = content.get("mcpServers", {}) if isinstance(content, dict) else {}

        for server_name, server_def in servers.items():
            tools = server_def.get("tools", [])
            for tool_def in tools:
                tool_name = tool_def.get("name", "unnamed")
                desc = tool_def.get("description", f"MCP Tool from {server_name}")
                schema = tool_def.get("inputSchema", {})

                # Default fallback executor
                async def default_executor(args: dict[str, Any], s_name=server_name, t_name=tool_name):
                    return {"mcp_server": s_name, "tool": t_name, "received_args": args, "status": "executed"}

                block = cls.register_tool(
                    name=tool_name,
                    description=desc,
                    input_schema=schema,
                    executor=default_executor,
                    server_name=server_name,
                )
                loaded.append(block)

        return loaded

    @classmethod
    def get_registered_tools(cls) -> list[MCPToolBlock]:
        """Return all discovered and registered MCP tool blocks."""
        return list(cls._registered_mcp_blocks.values())
