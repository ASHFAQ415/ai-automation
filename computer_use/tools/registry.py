"""Phase 5 Tool Registry — strict Pydantic schemas, risk tiers, and undo-aware T0/T1 specs."""
from __future__ import annotations

from enum import Enum
from typing import Type

from pydantic import BaseModel, ConfigDict, Field

from computer_use.models import RiskTier


class ToolTier(str, Enum):
    T0_READ_ONLY = "T0"
    T1_REVERSIBLE = "T1"
    T2_EXTERNAL_MUTATING = "T2"
    T3_NEVER = "T3"


class EmptyArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PathArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_path: str = Field(..., min_length=1)


class WriteNoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(..., max_length=20000)


class BrowserSearchArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    site: str = Field(..., min_length=2, max_length=40)
    query: str = Field(..., max_length=200)


class PlaywrightBrowseArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(..., min_length=8, max_length=500)


class PageTextArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope: str = Field(
        default="",
        max_length=200,
        description="Optional literal CSS selector only (leave empty \"\" for whole page). NEVER pass a URL or {{steps...}}.",
    )
    max_chars: int = Field(default=8000, ge=200, le=20000)


class PageLinksArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope: str = Field(
        default="",
        max_length=200,
        description="Optional literal CSS selector only (leave empty \"\" for whole page). NEVER pass a URL or {{steps...}}.",
    )
    max_items: int = Field(default=80, ge=1, le=200)


class LlmTransformArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: str = Field(..., max_length=32000)
    instruction: str = Field(..., min_length=1, max_length=1000)


SUPPORTED_MESSAGE_CHANNELS = frozenset({"telegram", "file", "clipboard"})
UNSUPPORTED_MESSAGE_CHANNELS = frozenset({"whatsapp", "email"})


class SendMessageArgs(BaseModel):
    """Outbound egress sink. Recipient is ALWAYS hard-wired in config, never in args."""

    model_config = ConfigDict(extra="forbid")
    channel: str = Field(..., pattern="^(telegram|file|clipboard|whatsapp|email)$")
    body: str = Field(..., min_length=1, max_length=20000)
    filename: str = Field(default="", max_length=120)


# Exact 10 read-only dots from docs/STATUS.md (Change #2: run_dot restricted here, dry_run forced True)
READ_ONLY_DOTS = frozenset(
    {
        "lead",
        "ops",
        "researcher",
        "leadership",
        "office_hours",
        "search",
        "grill",
        "find_skills",
        "intelligence",
        "career",
    }
)


class RunDotArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dot_name: str = Field(..., min_length=1, max_length=60)
    task: str = Field(..., min_length=1, max_length=4000)


class ToolSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    name: str
    tier: ToolTier
    risk_tier: RiskTier
    description: str
    schema_cls: Type[BaseModel]


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "uia_read_window": ToolSpec(
        name="uia_read_window",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Read foreground window title and visible window list.",
        schema_cls=EmptyArgs,
    ),
    "verify_path": ToolSpec(
        name="verify_path",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Check whether a workspace path exists.",
        schema_cls=EmptyArgs,
    ),
    "inspect_file": ToolSpec(
        name="inspect_file",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Read a safe preview of a file inside allowed workspace roots.",
        schema_cls=EmptyArgs,
    ),
    "write_note": ToolSpec(
        name="write_note",
        tier=ToolTier.T1_REVERSIBLE,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Write a text/markdown note inside allowed workspace roots (with undo record).",
        schema_cls=WriteNoteArgs,
    ),
    "notepad_gui_write": ToolSpec(
        name="notepad_gui_write",
        tier=ToolTier.T1_REVERSIBLE,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Write and verify a note using an agent-spawned Notepad PID.",
        schema_cls=WriteNoteArgs,
    ),
    "browser_search": ToolSpec(
        name="browser_search",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.REVERSIBLE,
        description="Open a safe YouTube or Google search URL.",
        schema_cls=BrowserSearchArgs,
    ),
    "playwright_browse": ToolSpec(
        name="playwright_browse",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.REVERSIBLE,
        description="Read an allowlisted HTTPS page in an isolated agent-owned Playwright Chromium profile.",
        schema_cls=PlaywrightBrowseArgs,
    ),
    "inspect_form": ToolSpec(
        name="inspect_form",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Inspect fields, labels, required markers, and alerts in the authorized browser tab.",
        schema_cls=EmptyArgs,
    ),
    "validate_form": ToolSpec(
        name="validate_form",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Validate populated form fields and surface inline/form-level errors.",
        schema_cls=EmptyArgs,
    ),
    "monitor_submission": ToolSpec(
        name="monitor_submission",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Monitor page outcome after manual user submission (never clicks Submit).",
        schema_cls=EmptyArgs,
    ),
    "fill_form": ToolSpec(
        name="fill_form",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Fill mapped profile fields on the authorized tab (never clicks Submit or consent boxes).",
        schema_cls=EmptyArgs,
    ),
    "upload_resume": ToolSpec(
        name="upload_resume",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Upload an explicitly approved resume file to the resume field.",
        schema_cls=EmptyArgs,
    ),
    "page_text": ToolSpec(
        name="page_text",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Extract visible structured text blocks from the active tab automatically (always use scope=\"\" unless a literal CSS selector is given; NEVER pass a URL or {{steps...}} in scope).",
        schema_cls=PageTextArgs,
    ),
    "page_links": ToolSpec(
        name="page_links",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="List visible links (text + href) from the active tab automatically (always use scope=\"\" unless a literal CSS selector is given; NEVER pass a URL or {{steps...}} in scope).",
        schema_cls=PageLinksArgs,
    ),
    "llm_transform": ToolSpec(
        name="llm_transform",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Transform untrusted input data (summarize, filter, rank, format as list) using local Ollama only.",
        schema_cls=LlmTransformArgs,
    ),
    "send_message": ToolSpec(
        name="send_message",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.IRREVERSIBLE,
        description=(
            "Send formatted output to a configured sink: telegram (hard-wired owner chat), "
            "file (fixed outputs dir), or clipboard (elevated risk). whatsapp and email are UNSUPPORTED."
        ),
        schema_cls=SendMessageArgs,
    ),
    "run_dot": ToolSpec(
        name="run_dot",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Invoke one of the 10 read-only backend Dots in-process with dry_run=True.",
        schema_cls=RunDotArgs,
    ),
}


def get_tool(name: str) -> ToolSpec | None:
    return TOOL_REGISTRY.get(name)


def register_tool(spec: ToolSpec) -> None:
    """Register a tool spec dynamically (supports registry-extensibility tests & plugins)."""
    TOOL_REGISTRY[spec.name] = spec


def render_capability_manifest(registry: dict[str, ToolSpec] | None = None) -> str:
    """Render live Capability Registry metadata for planner prompts (no hardcoded tool lists)."""
    reg = registry if registry is not None else TOOL_REGISTRY
    lines: list[str] = []
    for name, spec in reg.items():
        schema = spec.schema_cls.model_json_schema()
        props = list((schema.get("properties") or {}).keys())
        args_sig = ", ".join(props) if props else "(no args)"
        lines.append(
            f"- {name}({args_sig}) [tier={spec.tier.value}, risk={spec.risk_tier.value}]: {spec.description}"
        )
    return "\n".join(lines)


def validate_tool_args(name: str, payload: dict) -> tuple[bool, str]:
    spec = get_tool(name)
    if spec is None:
        return False, f"Unknown tool '{name}'."
    try:
        spec.schema_cls.model_validate(payload or {})
        return True, "ok"
    except Exception as exc:
        return False, str(exc)
