"""Architecture Analysis & Codebase Deepening Tool Blocks for Hermes Swarm."""
from __future__ import annotations

import logging
from typing import Any, ClassVar, Type

from pydantic import Field

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)
from app.services.architecture.architecture_analyzer import architecture_analyzer

logger = logging.getLogger("blocks.architecture")


class AnalyzeArchitectureInput(BlockInput):
    target_path: str = Field(
        default="",
        description="Path or module directory to scan (e.g. 'backend/app' or blank for whole repository)",
    )


class AnalyzeArchitectureOutput(BlockOutput):
    target: str
    scanned_modules_count: int
    total_loc: int
    shallow_count: int
    deep_count: int
    report_html_path: str
    top_candidates: list[dict[str, Any]]


@register_block
class AnalyzeArchitectureBlock(Block):
    id: ClassVar[str] = "analyze_architecture"
    name: ClassVar[str] = "Codebase Architecture Deepening Analyzer"
    description: ClassVar[str] = (
        "Scans codebase modules for John Ousterhout depth (interface surface vs implementation complexity), "
        "detects shallow pass-throughs, and generates an interactive HTML architecture report with Mermaid diagrams."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = AnalyzeArchitectureInput
    output_schema: ClassVar[Type[BlockOutput]] = AnalyzeArchitectureOutput

    async def run(self, inputs: AnalyzeArchitectureInput) -> AnalyzeArchitectureOutput:
        scan_res = architecture_analyzer.scan(inputs.target_path)
        report_path = architecture_analyzer.generate_html_report(scan_res)
        return AnalyzeArchitectureOutput(
            target=scan_res["target"],
            scanned_modules_count=scan_res["scanned_modules_count"],
            total_loc=scan_res["total_loc"],
            shallow_count=scan_res["shallow_count"],
            deep_count=scan_res["deep_count"],
            report_html_path=str(report_path),
            top_candidates=scan_res.get("deepening_candidates", []),
        )

