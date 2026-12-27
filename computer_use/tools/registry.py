"""Phase 5 Tool Registry — strict Pydantic schemas, risk tiers, and undo-aware T0/T1 specs."""
from __future__ import annotations

from collections.abc import Callable
from enum import Enum
from typing import Any, Type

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


class GenericOutput(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    output: Any = ""


class TextOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = ""


class DispatchOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: str = ""
    delivered: bool = False
    sha256: str = ""


class ToolSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    name: str
    tier: ToolTier
    risk_tier: RiskTier
    description: str
    schema_cls: Type[BaseModel]
    output_schema: Type[BaseModel] = GenericOutput
    verify_description: str = "Verify observable side effect or non-empty structured output."
    verify_fn: Callable[[dict[str, Any], Any], tuple[bool, str]] | None = None
    undo_strategy: str = "cannot"
    timeout_s: float = Field(default=30.0, gt=0.0, le=300.0)
    test_ref: str = "computer_use/evals/test_phase2_capabilities.py"
    mutating: bool = False
    handler: Callable[[dict[str, Any]], Any] | None = None


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "uia_read_window": ToolSpec(
        name="uia_read_window",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Read foreground window title and visible window list.",
        schema_cls=EmptyArgs,
        output_schema=TextOutput,
        verify_description="Non-empty window title list or explicit unavailable status.",
        undo_strategy="none (read-only)",
        timeout_s=10.0,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=False,
    ),
    "verify_path": ToolSpec(
        name="verify_path",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Check whether a workspace path exists.",
        schema_cls=EmptyArgs,
        output_schema=GenericOutput,
        verify_description="Filesystem stat confirms existence boolean.",
        undo_strategy="none (read-only)",
        timeout_s=5.0,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=False,
    ),
    "inspect_file": ToolSpec(
        name="inspect_file",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Read a safe preview of a file inside allowed workspace roots.",
        schema_cls=EmptyArgs,
        output_schema=TextOutput,
        verify_description="Read bytes within allowed roots; truncated preview returned.",
        undo_strategy="none (read-only)",
        timeout_s=10.0,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=False,
    ),
    "write_note": ToolSpec(
        name="write_note",
        tier=ToolTier.T1_REVERSIBLE,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Write a text/markdown note inside allowed workspace roots (with undo record).",
        schema_cls=WriteNoteArgs,
        output_schema=GenericOutput,
        verify_description="Read back written file and match SHA-256 digest.",
        undo_strategy="Restore prior file snapshot or delete newly created note.",
        timeout_s=15.0,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=True,
    ),
    "notepad_gui_write": ToolSpec(
        name="notepad_gui_write",
        tier=ToolTier.T1_REVERSIBLE,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Write and verify a note using an agent-spawned Notepad PID.",
        schema_cls=WriteNoteArgs,
        output_schema=GenericOutput,
        verify_description="Read back saved note file and confirm exact text match.",
        undo_strategy="Close owned PID and remove temporary note file.",
        timeout_s=30.0,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=True,
    ),
    "browser_search": ToolSpec(
        name="browser_search",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.REVERSIBLE,
        description="Open a safe YouTube or Google search URL.",
        schema_cls=BrowserSearchArgs,
        output_schema=GenericOutput,
        verify_description="Active tab host matches target search site after navigation.",
        undo_strategy="Navigate back in browser history.",
        timeout_s=20.0,
        test_ref="computer_use/evals/test_step2_general_primitives.py",
        mutating=True,
    ),
    "playwright_browse": ToolSpec(
        name="playwright_browse",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.REVERSIBLE,
        description="Read an allowlisted HTTPS page in an isolated agent-owned Playwright Chromium profile.",
        schema_cls=PlaywrightBrowseArgs,
        output_schema=TextOutput,
        verify_description="Final URL stays on allowlisted HTTPS origin with non-empty text.",
        undo_strategy="Close isolated browser context.",
        timeout_s=45.0,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=True,
    ),
    "inspect_form": ToolSpec(
        name="inspect_form",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Inspect fields, labels, required markers, and alerts in the authorized browser tab.",
        schema_cls=EmptyArgs,
        output_schema=GenericOutput,
        verify_description="Returned scan contains tab URL and structured field list.",
        undo_strategy="none (read-only)",
        timeout_s=20.0,
        test_ref="computer_use/evals/test_phase0_trust.py",
        mutating=False,
    ),
    "validate_form": ToolSpec(
        name="validate_form",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Validate populated form fields and surface inline/form-level errors.",
        schema_cls=EmptyArgs,
        output_schema=GenericOutput,
        verify_description="Readback matches intended values and lists remaining errors.",
        undo_strategy="none (read-only)",
        timeout_s=15.0,
        test_ref="computer_use/evals/test_phase0_trust.py",
        mutating=False,
    ),
    "monitor_submission": ToolSpec(
        name="monitor_submission",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Monitor page outcome after manual user submission (never clicks Submit).",
        schema_cls=EmptyArgs,
        output_schema=GenericOutput,
        verify_description="Reports confirmation indicator, error banner, or pending state.",
        undo_strategy="none (read-only)",
        timeout_s=30.0,
        test_ref="computer_use/evals/test_phase0_trust.py",
        mutating=False,
    ),
    "fill_form": ToolSpec(
        name="fill_form",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Fill mapped profile fields on the authorized tab (never clicks Submit or consent boxes).",
        schema_cls=EmptyArgs,
        output_schema=GenericOutput,
        verify_description="Post-fill scan confirms field values; Submit remains manual.",
        undo_strategy="Clear filled fields manually or reload tab before submitting.",
        timeout_s=30.0,
        test_ref="computer_use/evals/test_phase0_trust.py",
        mutating=True,
    ),
    "upload_resume": ToolSpec(
        name="upload_resume",
        tier=ToolTier.T2_EXTERNAL_MUTATING,
        risk_tier=RiskTier.IRREVERSIBLE,
        description="Upload an explicitly approved resume file to the resume field.",
        schema_cls=EmptyArgs,
        output_schema=GenericOutput,
        verify_description="Displayed filename matches approved resume path.",
        undo_strategy="Remove or replace file in form before manual Submit.",
        timeout_s=30.0,
        test_ref="computer_use/evals/test_phase0_trust.py",
        mutating=True,
    ),
    "page_text": ToolSpec(
        name="page_text",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Extract visible structured text blocks from the active tab automatically (always use scope=\"\" unless a literal CSS selector is given; NEVER pass a URL or {{steps...}} in scope).",
        schema_cls=PageTextArgs,
        output_schema=TextOutput,
        verify_description="Non-empty untrusted-wrapped text from trusted active tab.",
        undo_strategy="none (read-only)",
        timeout_s=20.0,
        test_ref="computer_use/evals/test_step2_general_primitives.py",
        mutating=False,
    ),
    "page_links": ToolSpec(
        name="page_links",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="List visible links (text + href) from the active tab automatically (always use scope=\"\" unless a literal CSS selector is given; NEVER pass a URL or {{steps...}} in scope).",
        schema_cls=PageLinksArgs,
        output_schema=GenericOutput,
        verify_description="Structured list of visible http(s) links from trusted tab.",
        undo_strategy="none (read-only)",
        timeout_s=20.0,
        test_ref="computer_use/evals/test_step2_general_primitives.py",
        mutating=False,
    ),
    "llm_transform": ToolSpec(
        name="llm_transform",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Transform untrusted input data (summarize, filter, rank, format as list) using local Ollama only.",
        schema_cls=LlmTransformArgs,
        output_schema=TextOutput,
        verify_description="Returns local-model transformed text without cloud fallback.",
        undo_strategy="none (read-only)",
        timeout_s=60.0,
        test_ref="computer_use/evals/test_step2_general_primitives.py",
        mutating=False,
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
        output_schema=DispatchOutput,
        verify_description="Sink returns ok and SHA-256 matches approved preview body.",
        undo_strategy="cannot (telegram/clipboard); delete file in outputs dir for file sink.",
        timeout_s=30.0,
        test_ref="computer_use/evals/test_task4_leak_paths.py",
        mutating=True,
    ),
    "run_dot": ToolSpec(
        name="run_dot",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description="Invoke one of the 10 read-only backend Dots in-process with dry_run=True.",
        schema_cls=RunDotArgs,
        output_schema=TextOutput,
        verify_description="Allowlisted read-only Dot returns text with dry_run=True.",
        undo_strategy="none (read-only)",
        timeout_s=60.0,
        test_ref="computer_use/evals/test_step2_general_primitives.py",
        mutating=False,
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
            f"- {name}({args_sig}) [tier={spec.tier.value}, risk={spec.risk_tier.value}, "
            f"timeout={spec.timeout_s:g}s, undo={spec.undo_strategy}, verify={spec.verify_description}]: "
            f"{spec.description}"
        )
    return "\n".join(lines)


class DotTaskArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: str = Field(..., min_length=1, max_length=4000)


def build_readonly_dot_capability(
    dot_name: str,
    *,
    runner: Callable[[str, str], str] | None = None,
    timeout_s: float = 60.0,
) -> ToolSpec:
    """Wrap one allowlisted read-only backend Dot as a T0 ToolSpec (dry_run=True forced)."""
    key = (dot_name or "").strip().lower()
    if key not in READ_ONLY_DOTS:
        raise ValueError(
            f"Dot '{dot_name}' is not in READ_ONLY_DOTS; write/unknown Dots cannot be wrapped automatically."
        )

    def _invoke(args: dict[str, Any]) -> str:
        task_text = str(args.get("task", ""))
        if runner is not None:
            return str(runner(key, task_text))
        from computer_use.plan_executor import _default_run_dot

        return str(_default_run_dot(key, task_text))

    return ToolSpec(
        name=f"dot.{key}",
        tier=ToolTier.T0_READ_ONLY,
        risk_tier=RiskTier.READ_ONLY,
        description=f"Run read-only backend Dot '{key}' in-process (dry_run=True forced).",
        schema_cls=DotTaskArgs,
        output_schema=TextOutput,
        verify_description="Non-empty text response from read-only Dot with dry_run=True.",
        verify_fn=lambda _args, out: (bool(str(out).strip()), f"Dot '{key}' returned empty output."),
        undo_strategy="none (read-only)",
        timeout_s=timeout_s,
        test_ref="computer_use/evals/test_phase2_capabilities.py",
        mutating=False,
        handler=_invoke,
    )


def register_readonly_dot_capabilities(
    *,
    runner: Callable[[str, str], str] | None = None,
) -> list[str]:
    """Register all 10 read-only backend Dots into TOOL_REGISTRY as dot.<name>."""
    names: list[str] = []
    for dot_name in sorted(READ_ONLY_DOTS):
        spec = build_readonly_dot_capability(dot_name, runner=runner)
        register_tool(spec)
        names.append(spec.name)
    return names


def validate_tool_args(name: str, payload: dict) -> tuple[bool, str]:
    spec = get_tool(name)
    if spec is None:
        return False, f"Unknown tool '{name}'."
    try:
        spec.schema_cls.model_validate(payload or {})
        return True, "ok"
    except Exception as exc:
        return False, str(exc)
