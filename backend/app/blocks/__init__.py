"""AutoGPT-inspired typed Blocks package for Hermes.

Auto-imports and registers all block implementations.
"""
from __future__ import annotations

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockExecutionResult,
    BlockInput,
    BlockOutput,
    BlockRegistry,
    BlockSchema,
    BlockStatus,
    SideEffect,
    register_block,
)
from app.blocks.mcp_blocks import (
    MCPDiscoveryService,
    MCPToolBlock,
    create_pydantic_schema_from_mcp_json,
)

# Auto-import concrete block modules to trigger registration
import app.blocks.db_blocks  # noqa: F401
import app.blocks.mcp_blocks  # noqa: F401
import app.blocks.developer_blocks  # noqa: F401
import app.blocks.instagram_blocks  # noqa: F401
import app.blocks.web_design_blocks  # noqa: F401
import app.blocks.spatial_blocks  # noqa: F401
import app.blocks.reverse_engineering_blocks  # noqa: F401
import app.blocks.ai_search_blocks  # noqa: F401
import app.blocks.growth_blocks  # noqa: F401
import app.blocks.architecture_blocks  # noqa: F401
import app.blocks.unslop_blocks  # noqa: F401  — unslop 9-pass anti-AI-slop blocks
import app.blocks.swarm_blocks  # noqa: F401  — swarm orchestration and shortlisting blocks
import app.blocks.anime_studio_blocks  # noqa: F401  — 3D anime cel-shading & voice cloning blocks
import app.blocks.video_blocks  # noqa: F401  — MoneyPrinterTurbo video generation & clipping blocks
import app.blocks.frontend_blocks  # noqa: F401  — Frontend engineering: inspect, create, quality-score blocks
import app.blocks.job_blocks  # noqa: F401  — Autonomous job search & career discovery blocks


__all__ = [
    "Block",
    "BlockCategory",
    "BlockExecutionResult",
    "BlockInput",
    "BlockOutput",
    "BlockRegistry",
    "BlockSchema",
    "BlockStatus",
    "MCPDiscoveryService",
    "MCPToolBlock",
    "SideEffect",
    "create_pydantic_schema_from_mcp_json",
    "register_block",
]
