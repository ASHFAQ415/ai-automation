"""AutoGPT-inspired Block Architecture for Hermes.

Each Block is a self-contained, typed action unit with Pydantic input/output schemas.
Blocks are composable into DAGs, callable by Dots via the ReAct loop, and gated
by explicit safety policies (READ, WRITE, IRREVERSIBLE).
"""
from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, ClassVar, Type

from pydantic import BaseModel, ConfigDict

logger = logging.getLogger("blocks")


# ---------------------------------------------------------------------------
# Safety & Permission Classification
# ---------------------------------------------------------------------------

class SideEffect(str, Enum):
    """Side-effect classification for execution gating."""
    READ = "read"                    # Safe queries, reports, stats (can run freely)
    WRITE = "write"                  # Idempotent mutations (CRM records, drafting)
    IRREVERSIBLE = "irreversible"    # High-impact actions (triggering builds, sending external emails/payments)


# ---------------------------------------------------------------------------
# Base schemas
# ---------------------------------------------------------------------------

class BlockSchema(BaseModel):
    """Base class for Block schemas (backwards-compatible with extra fields allowed)."""
    model_config = ConfigDict(extra="allow")


class BlockInput(BaseModel):
    """Base class for all Block input schemas with strict parameter validation."""
    model_config = ConfigDict(extra="forbid")


class BlockOutput(BaseModel):
    """Base class for all Block output schemas."""
    model_config = ConfigDict(extra="allow")


class BlockCategory(str, Enum):
    DATABASE = "database"
    AI = "ai"
    NOTIFICATION = "notification"
    CODE = "code"
    WEB = "web"
    SKILL = "skill"
    CONTROL = "control"
    UTILITY = "utility"


# ---------------------------------------------------------------------------
# Execution metadata
# ---------------------------------------------------------------------------

class BlockStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    APPROVAL_REQUIRED = "approval_required"


@dataclass
class BlockExecutionResult:
    block_id: str
    block_name: str
    status: BlockStatus
    output: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    duration_ms: float = 0.0
    step: int = 0


# ---------------------------------------------------------------------------
# Abstract Block
# ---------------------------------------------------------------------------

def _extract_schema_type(param_meta: dict[str, Any]) -> str:
    """Helper to cleanly extract type string from Pydantic JSON schema (handling anyOf/null)."""
    if "type" in param_meta:
        return str(param_meta["type"])
    if "anyOf" in param_meta:
        non_null_types = [t.get("type") for t in param_meta["anyOf"] if t.get("type") != "null"]
        if non_null_types:
            return str(non_null_types[0])
    return "any"


class Block(ABC):
    """Abstract base for all Hermes Blocks.

    Inspired by AutoGPT's Block architecture — each block has:
    - Typed Pydantic input/output schemas (strict input validation)
    - A single `run()` async method
    - Safety classification (READ, WRITE, IRREVERSIBLE)
    - Metadata for discovery and LLM prompting
    - A `test_input()` for validation and smoke tests

    Usage:
        block = QueryLeadsBlock()
        result = await block.run(QueryLeadsInput(limit=5))
    """

    id: ClassVar[str]           # e.g. "query_leads"
    name: ClassVar[str]         # e.g. "Query Leads"
    description: ClassVar[str]  # human-readable purpose
    category: ClassVar[BlockCategory]
    input_schema: ClassVar[Type[BaseModel]]
    output_schema: ClassVar[Type[BaseModel]]
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 30.0
    required_role: ClassVar[str] = "user"

    @abstractmethod
    async def run(self, input_data: Any) -> Any:
        """Execute the Block with typed input and return typed output."""
        ...

    def test_input(self) -> BaseModel:
        """Return a safe default input for smoke-testing this Block."""
        return self.input_schema()

    def to_dict(self) -> dict[str, Any]:
        """Serialize block metadata for LLM tool descriptions."""
        try:
            schema = self.input_schema.model_json_schema()
            props = schema.get("properties", {})
        except Exception:
            props = {}

        params = []
        for param_name, param_meta in props.items():
            params.append({
                "name": param_name,
                "type": _extract_schema_type(param_meta),
                "description": param_meta.get("description", ""),
                "required": param_name in schema.get("required", []),
            })

        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "side_effect": self.side_effect.value,
            "parameters": params,
        }

    def format_for_prompt(self) -> str:
        """Format this block as an LLM-readable tool description."""
        try:
            schema = self.input_schema.model_json_schema()
            props = schema.get("properties", {})
        except Exception:
            props = {}

        params_str = ", ".join(
            f"{k}: {_extract_schema_type(v)}" for k, v in props.items()
        )
        side_tag = f" [{self.side_effect.value.upper()}]" if self.side_effect != SideEffect.READ else ""
        return f"- `{self.id}({params_str})` — {self.description}{side_tag}"


# ---------------------------------------------------------------------------
# Block Registry
# ---------------------------------------------------------------------------

class BlockRegistry:
    """Singleton registry of all available Blocks with alias resolution."""
    _registry: dict[str, Block] = {}
    _aliases: dict[str, str] = {}

    @classmethod
    def register(cls, block: Block) -> None:
        cls._registry[block.id] = block
        logger.debug("Registered block: %s (%s)", block.id, block.side_effect.value)

    @classmethod
    def register_alias(cls, alias: str, canonical_id: str) -> None:
        """Register an alias mapping (e.g. 'get_lead_details' -> 'get_lead_detail')."""
        cls._aliases[alias] = canonical_id
        logger.debug("Registered block alias: %s -> %s", alias, canonical_id)

    @classmethod
    def resolve_id(cls, block_id: str) -> str:
        """Resolve an alias to its canonical block ID."""
        return cls._aliases.get(block_id, block_id)

    @classmethod
    def get(cls, block_id: str) -> Block | None:
        canonical_id = cls.resolve_id(block_id)
        return cls._registry.get(canonical_id)

    @classmethod
    def all(cls) -> list[Block]:
        return list(cls._registry.values())

    @classmethod
    def all_by_category(cls, category: BlockCategory) -> list[Block]:
        return [b for b in cls._registry.values() if b.category == category]

    @classmethod
    def get_tools_description(cls) -> str:
        """Format all registered blocks as an LLM system prompt tool list."""
        lines = ["AVAILABLE TOOLS (Blocks):"]
        by_cat: dict[str, list[str]] = {}
        for block in cls._registry.values():
            cat = block.category.value.upper()
            by_cat.setdefault(cat, []).append(block.format_for_prompt())
        for cat, items in by_cat.items():
            lines.append(f"\n[{cat}]")
            lines.extend(items)
        return "\n".join(lines)

    @classmethod
    async def execute(
        cls,
        block_id: str,
        raw_input: dict[str, Any],
        step: int = 0,
    ) -> BlockExecutionResult:
        """Find and run a block by ID with timeout enforcement and metadata."""
        import time

        canonical_id = cls.resolve_id(block_id)
        block = cls.get(canonical_id)
        if not block:
            return BlockExecutionResult(
                block_id=block_id,
                block_name=block_id,
                status=BlockStatus.FAILED,
                error=f"Block '{block_id}' not found in registry",
                step=step,
            )

        t0 = time.perf_counter()
        try:
            typed_input = block.input_schema(**raw_input)
            timeout = getattr(block, "timeout_s", 30.0)
            result = await asyncio.wait_for(block.run(typed_input), timeout=timeout)
            duration = (time.perf_counter() - t0) * 1000

            output_dict = result.model_dump() if hasattr(result, "model_dump") else (
                result.dict() if hasattr(result, "dict") else dict(result)
            )
            return BlockExecutionResult(
                block_id=block.id,
                block_name=block.name,
                status=BlockStatus.COMPLETED,
                output=output_dict,
                duration_ms=round(duration, 2),
                step=step,
            )
        except asyncio.TimeoutError:
            duration = (time.perf_counter() - t0) * 1000
            logger.error("Block '%s' timed out after %.1fs", block_id, timeout)
            return BlockExecutionResult(
                block_id=block.id,
                block_name=block.name,
                status=BlockStatus.FAILED,
                error=f"Block '{block_id}' timed out after {timeout} seconds",
                duration_ms=round(duration, 2),
                step=step,
            )
        except Exception as exc:
            duration = (time.perf_counter() - t0) * 1000
            logger.exception("Block '%s' failed: %s", block_id, exc)
            return BlockExecutionResult(
                block_id=block.id if hasattr(block, "id") else block_id,
                block_name=block.name if hasattr(block, "name") else block_id,
                status=BlockStatus.FAILED,
                error=str(exc),
                duration_ms=round(duration, 2),
                step=step,
            )


def register_block(block_item: Any) -> Any:
    """Decorator helper to auto-register a block class or instance."""
    if isinstance(block_item, type) and issubclass(block_item, Block):
        BlockRegistry.register(block_item())
    elif isinstance(block_item, Block):
        BlockRegistry.register(block_item)
    return block_item
