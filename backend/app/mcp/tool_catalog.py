"""MCP internal tool catalog with explicit capability bindings."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from app.services.capability_policy.capabilities import Capability


@dataclass
class ToolSpec:
    name: str
    capability: Capability
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[dict[str, Any]], Any] | None = None

    def execute(self, params: dict[str, Any]) -> dict[str, Any]:
        if self.handler:
            return self.handler(params)
        return {"result": f"Executed tool {self.name}", "params": params}


TOOL_CATALOG: dict[str, ToolSpec] = {
    "search_web": ToolSpec(
        name="search_web",
        capability=Capability.network_fetch,
        description="Search public web sources and research documentation",
        input_schema={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    ),
    "read_file": ToolSpec(
        name="read_file",
        capability=Capability.filesystem_read,
        description="Read file contents from the sandboxed project workspace",
        input_schema={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    ),
    "write_file": ToolSpec(
        name="write_file",
        capability=Capability.filesystem_write,
        description="Write or overwrite a file in the sandboxed project workspace",
        input_schema={"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]},
    ),
    "execute_command": ToolSpec(
        name="execute_command",
        capability=Capability.process_execute,
        description="Execute a sandboxed shell command or test suite runner",
        input_schema={"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]},
    ),
    "deploy_preview": ToolSpec(
        name="deploy_preview",
        capability=Capability.deployment_preview,
        description="Deploy project build to a temporary Cloudflare preview tunnel",
        input_schema={"type": "object", "properties": {"project_id": {"type": "string"}}, "required": ["project_id"]},
    ),
}

