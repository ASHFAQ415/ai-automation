"""Phase 7 Intent Router — deterministic rules first, bounded planner second."""
from __future__ import annotations

import re
from pathlib import Path

from computer_use.models import ProposedAction, RiskTier

_SEARCH_RE = re.compile(
    r"^(?:open\s+(youtube|google|linkedin)\s+(?:and\s+)?search\s+(?:for\s+)?|search\s+(youtube|google|linkedin)\s+(?:for\s+)?)(.+)$",
    re.IGNORECASE,
)
_OPEN_HOME_RE = re.compile(
    r"^(?:open|launch|go\s+to)\s+(youtube|google|linkedin|github|wikipedia|naukri|indeed|wellfound|internshala|gmail)(?:\s+(?:and\s+)?(.+))?$",
    re.IGNORECASE,
)
_BROWSE_RE = re.compile(r"^(?:browse|open\s+page|read\s+url)\s+(https://\S+)$", re.IGNORECASE)
_WRITE_NOTE_RE = re.compile(r"^write\s+note\s+([^\s:]+)\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL)


def route_user_intent(text: str, workspace_root: Path) -> tuple[list[ProposedAction], str] | None:
    """Rules-first deterministic intent router returning (steps, summary) or None."""
    clean = (text or "").strip()
    if clean.lower().startswith("/cu "):
        clean = clean[4:].strip()
    if not clean:
        return None

    m_search = _SEARCH_RE.match(clean)
    if m_search:
        site = (m_search.group(1) or m_search.group(2) or "youtube").lower()
        query = m_search.group(3).strip().strip('"').strip("'")
        if query:
            act = ProposedAction(
                action_type="browser_search",
                target_app="browser",
                payload={"site": site, "query": query},
                mutating=True,
                risk_tier=RiskTier.REVERSIBLE,
            )
            return [act], f"Open {site.title()} and search for \"{query}\""

    m_home = _OPEN_HOME_RE.match(clean)
    if m_home:
        site = m_home.group(1).lower()
        tail = (m_home.group(2) or "").strip()
        query = "jobs" if (site == "linkedin" and "job" in tail.lower()) else ""
        act = ProposedAction(
            action_type="browser_search",
            target_app="browser",
            payload={"site": site, "query": query},
            mutating=True,
            risk_tier=RiskTier.REVERSIBLE,
        )
        label = f"Open {site.title()} Jobs" if query == "jobs" else f"Open {site.title()}"
        return [act], label

    m_browse = _BROWSE_RE.match(clean)
    if m_browse:
        url = m_browse.group(1).strip()
        act = ProposedAction(
            action_type="playwright_browse",
            target_app="browser",
            payload={"url": url},
            mutating=True,
            risk_tier=RiskTier.REVERSIBLE,
        )
        return [act], f"Browse allowlisted URL in isolated profile: {url}"

    m_note = _WRITE_NOTE_RE.match(clean)
    if m_note:
        rel = m_note.group(1).strip()
        content = m_note.group(2).strip()
        target = str((workspace_root / "logs" / "dev" / "notes" / Path(rel).name))
        act = ProposedAction(
            action_type="write_note",
            target_app="workspace",
            target_path=target,
            payload={"content": content},
            mutating=True,
            risk_tier=RiskTier.IRREVERSIBLE,
        )
        return [act], f"Write note '{Path(target).name}'"

    return None
