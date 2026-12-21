"""Validated Multi-Step Intent Parser & Rules-First Router.

Replaces greedy single-phrase regexes that could silently drop trailing clauses
(e.g. "open youtube and play endgame movie").

Every clause in a compound command is parsed into a strict Pydantic model:
  - Supported clauses produce a validated `ProposedAction`.
  - Unsupported clauses (e.g. play/click/submit/buy/login) are explicitly recorded
    in `unsupported_clauses` so the UI tells the user plainly instead of dropping them.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from computer_use.models import ProposedAction, RiskTier

KNOWN_SITES = frozenset(
    {"youtube", "google", "linkedin", "github", "wikipedia", "naukri", "indeed", "wellfound", "internshala", "gmail"}
)

_CLAUSE_SPLIT_RE = re.compile(r"\s*(?:,\s*then\s+|\bthen\b|\band\b|;)\s*", re.IGNORECASE)
_UNSUPPORTED_VERB_RE = re.compile(
    r"^(play|watch|click|press|tap|submit|send\s+application|buy|purchase|pay|login|log\s+in|sign\s+in|download|install|delete|remove|move\s+mouse)\b",
    re.IGNORECASE,
)


class ParsedClause(BaseModel):
    """One parsed clause of a potentially multi-step natural-language command."""

    model_config = ConfigDict(extra="forbid")

    raw_clause: str
    kind: Literal["open_site", "search_site", "browse_url", "write_note", "unsupported", "unknown"]
    supported: bool
    action: ProposedAction | None = None
    reason: str = ""


class ParsedCommandPlan(BaseModel):
    """Strict Pydantic result of parsing a single or compound user command."""

    model_config = ConfigDict(extra="forbid")

    raw_command: str
    clauses: list[ParsedClause] = Field(default_factory=list)
    supported_steps: list[ProposedAction] = Field(default_factory=list)
    unsupported_clauses: list[str] = Field(default_factory=list)
    summary: str = ""
    has_unsupported: bool = False
    final_status: Literal["SUCCEEDED", "PARTIAL", "UNSUPPORTED"] = "UNSUPPORTED"
    explanation: str = ""


def _parse_single_clause(clause: str, workspace_root: Path, site_context: str | None) -> tuple[ParsedClause, str | None]:
    c = clause.strip()
    low = c.lower()

    # Explicitly catch unsupported browser/desktop actions (no silent drop!)
    m_unsup = _UNSUPPORTED_VERB_RE.match(c)
    if m_unsup:
        verb = m_unsup.group(1).lower()
        return (
            ParsedClause(
                raw_clause=c,
                kind="unsupported",
                supported=False,
                reason=f"'{verb}' isn't supported yet (Browser Bridge only supports opening safe URLs and filling forms — no clicking, playing, mouse control, or submitting).",
            ),
            site_context,
        )

    # browse https://...
    m_browse = re.match(r"^(?:browse|open\s+page|read\s+url)\s+(https://\S+)$", c, re.IGNORECASE)
    if m_browse:
        url = m_browse.group(1).strip()
        act = ProposedAction(
            action_type="playwright_browse",
            target_app="browser",
            payload={"url": url},
            mutating=True,
            risk_tier=RiskTier.REVERSIBLE,
        )
        return ParsedClause(raw_clause=c, kind="browse_url", supported=True, action=act, reason=f"Browse {url}"), site_context

    # write note <file>: <content>
    m_note = re.match(r"^write\s+note\s+([^\s:]+)\s*:\s*(.+)$", c, re.IGNORECASE | re.DOTALL)
    if m_note:
        rel = Path(m_note.group(1).strip()).name
        content = m_note.group(2).strip()
        target = str(workspace_root / "logs" / "dev" / "notes" / rel)
        act = ProposedAction(
            action_type="write_note",
            target_app="workspace",
            target_path=target,
            payload={"content": content},
            mutating=True,
            risk_tier=RiskTier.IRREVERSIBLE,
        )
        return ParsedClause(raw_clause=c, kind="write_note", supported=True, action=act, reason=f"Write note '{rel}'"), site_context

    # search <site> for <query>  OR  search for <query> (reusing site_context)
    m_search_site = re.match(r"^search\s+([a-z]+)\s+(?:for\s+)?(.+)$", c, re.IGNORECASE)
    if m_search_site and m_search_site.group(1).lower() in KNOWN_SITES:
        site = m_search_site.group(1).lower()
        query = m_search_site.group(2).strip().strip('"').strip("'")
        act = ProposedAction(
            action_type="browser_search",
            target_app="browser",
            payload={"site": site, "query": query},
            mutating=True,
            risk_tier=RiskTier.REVERSIBLE,
        )
        return ParsedClause(raw_clause=c, kind="search_site", supported=True, action=act, reason=f"Search {site.title()} for '{query}'"), site

    m_search_ctx = re.match(r"^search\s+(?:for\s+)?(.+)$", c, re.IGNORECASE)
    if m_search_ctx:
        site = site_context if site_context in KNOWN_SITES else "google"
        query = m_search_ctx.group(1).strip().strip('"').strip("'")
        act = ProposedAction(
            action_type="browser_search",
            target_app="browser",
            payload={"site": site, "query": query},
            mutating=True,
            risk_tier=RiskTier.REVERSIBLE,
        )
        return ParsedClause(raw_clause=c, kind="search_site", supported=True, action=act, reason=f"Search {site.title()} for '{query}'"), site

    # open/launch/go to <known site>
    m_open = re.match(r"^(?:open|launch|go\s+to)\s+([a-z]+)$", c, re.IGNORECASE)
    if m_open and m_open.group(1).lower() in KNOWN_SITES:
        site = m_open.group(1).lower()
        act = ProposedAction(
            action_type="browser_search",
            target_app="browser",
            payload={"site": site, "query": ""},
            mutating=True,
            risk_tier=RiskTier.REVERSIBLE,
        )
        return ParsedClause(raw_clause=c, kind="open_site", supported=True, action=act, reason=f"Open {site.title()}"), site

    # apply for jobs (when paired with e.g. "open linkedin")
    if re.match(r"^apply\s+(?:for\s+)?jobs?$", low):
        if site_context == "linkedin":
            act = ProposedAction(
                action_type="browser_search",
                target_app="browser",
                payload={"site": "linkedin", "query": "jobs"},
                mutating=True,
                risk_tier=RiskTier.REVERSIBLE,
            )
            return ParsedClause(raw_clause=c, kind="open_site", supported=True, action=act, reason="Open LinkedIn Jobs"), site_context
        return (
            ParsedClause(
                raw_clause=c,
                kind="unsupported",
                supported=False,
                reason="Auto-applying/submitting isn't supported (open a job form tab and use Fill Form instead).",
            ),
            site_context,
        )

    return ParsedClause(raw_clause=c, kind="unknown", supported=False, reason="Not a recognized direct action."), site_context


def parse_multi_step_command(text: str, workspace_root: Path) -> ParsedCommandPlan:
    """Parse a single or compound natural-language command into validated JSON."""
    clean = (text or "").strip()
    if clean.lower().startswith("/cu "):
        clean = clean[4:].strip()
    if not clean:
        return ParsedCommandPlan(raw_command=text or "")

    raw_clauses = [p.strip() for p in _CLAUSE_SPLIT_RE.split(clean) if p.strip()]
    clauses: list[ParsedClause] = []
    supported: list[ProposedAction] = []
    unsupported: list[str] = []
    reasons: list[str] = []
    site_ctx: str | None = None

    for raw_c in raw_clauses:
        parsed, site_ctx = _parse_single_clause(raw_c, workspace_root, site_ctx)
        clauses.append(parsed)
        if parsed.supported and parsed.action is not None:
            supported.append(parsed.action)
        elif not parsed.supported:
            # Never silently drop ANY unsupported or unknown clause (BUG A fix)
            unsupported.append(parsed.raw_clause)
            reasons.append(parsed.reason or f"'{parsed.raw_clause}' is not supported yet.")

    # Deduplicate e.g. ["open linkedin", "apply for jobs"] -> keep the more specific LinkedIn Jobs action
    if len(supported) >= 2 and supported[0].action_type == "browser_search" and supported[0].payload.get("query") == "":
        if supported[1].action_type == "browser_search" and supported[1].payload.get("site") == supported[0].payload.get("site"):
            supported = supported[1:]

    summary = "; ".join(c.reason for c in clauses if c.supported and c.reason)
    has_unsup = bool(unsupported)
    if supported and not has_unsup:
        final_status: Literal["SUCCEEDED", "PARTIAL", "UNSUPPORTED"] = "SUCCEEDED"
        explanation = ""
    elif supported and has_unsup:
        final_status = "PARTIAL"
        detail = " ".join(r for r in reasons if r)
        explanation = f"Did: {summary} | Can't do yet: {', '.join(unsupported)}." + (f" {detail}" if detail else "")
    else:
        final_status = "UNSUPPORTED"
        detail = " ".join(r for r in reasons if r)
        explanation = (f"Can't do yet: {', '.join(unsupported)}." + (f" {detail}" if detail else "")) if has_unsup else "No runnable steps found."

    return ParsedCommandPlan(
        raw_command=text,
        clauses=clauses,
        supported_steps=supported,
        unsupported_clauses=unsupported,
        summary=summary,
        has_unsupported=has_unsup,
        final_status=final_status,
        explanation=explanation,
    )


def route_user_intent(text: str, workspace_root: Path) -> tuple[list[ProposedAction], str] | None:
    """Backwards-compatible router: returns (steps, summary) ONLY when no clause is unsupported."""
    plan = parse_multi_step_command(text, workspace_root)
    if plan.has_unsupported or not plan.supported_steps:
        return None
    return plan.supported_steps, plan.summary
