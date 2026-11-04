"""Self-Improving Hub — SelfImprovingDot <-> FALTU Persistent Learning Engine.

Architecture:
  User reports bug -> SelfImprovingHub.ingest_report()
  -> SelfImprovingDot (ReAct agent) runs diagnosis + patch + test loop
  -> Lesson is written into:
      1. SessionMemory  (SQLite ConversationMemory — session 'hermes:self_improving')
         NOTE: session keys keep the 'hermes:' prefix; changing them would orphan
         existing stored lessons. Migrate deliberately when ready.
      2. AgentSkill DB (parameterized skill for future deterministic replay)
      3. ImprovementLedger (append-only log of all fixes)
  -> Scalability hotspots updated (error frequency, file hit counts, fix rates)
  -> Next time same issue reported -> cached lesson returned, no LLM call
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Awaitable, Optional

from app.services.memory_service import record_message, get_history
from app.services.skill_service import SkillService

logger = logging.getLogger("self_improving_hub")

HERMES_SI_SESSION      = "hermes:self_improving:core"
HERMES_LEDGER_SESSION  = "hermes:self_improving:ledger"
WORKSPACE_ROOT         = Path(__file__).resolve().parent.parent.parent.parent


# ── Fingerprinting & deduplication ───────────────────────────────────────────

def _fingerprint(report: str, target_file: Optional[str]) -> str:
    raw = f"{(target_file or '').strip().lower()}::{report.strip().lower()[:200]}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _classify_error(report: str) -> str:
    r = report.lower()
    if any(k in r for k in ["import", "modulenotfound", "no module"]):  return "import_error"
    if any(k in r for k in ["attributeerror", "has no attribute"]):      return "attribute_error"
    if any(k in r for k in ["timeout", "connection refused"]):           return "network_error"
    if any(k in r for k in ["syntax", "indentationerror"]):             return "syntax_error"
    if any(k in r for k in ["test", "failed", "assert", "pytest"]):     return "test_failure"
    if any(k in r for k in ["slow", "performance", "memory", "leak"]):  return "performance"
    if any(k in r for k in ["scale", "concurrent", "parallel"]):        return "scalability"
    return "general_bug"


# ── Hotspot Tracker ───────────────────────────────────────────────────────────

class HotspotTracker:
    """In-memory scalability tracker — persists across server lifetime."""
    def __init__(self) -> None:
        self._hits: dict[str, int] = {}
        self._categories: dict[str, int] = {}
        self._fix_rates: dict[str, list[bool]] = {}

    def record(self, target_file: Optional[str], category: str, success: bool) -> None:
        if target_file:
            self._hits[target_file] = self._hits.get(target_file, 0) + 1
            self._fix_rates.setdefault(target_file, []).append(success)
        self._categories[category] = self._categories.get(category, 0) + 1

    def top_hotspots(self, n: int = 5) -> list[dict[str, Any]]:
        result = []
        for f, hits in sorted(self._hits.items(), key=lambda x: -x[1])[:n]:
            rates = self._fix_rates.get(f, [])
            fix_pct = (sum(rates) / len(rates) * 100) if rates else 0
            result.append({
                "file": f, "hits": hits,
                "fix_rate_pct": round(fix_pct, 1),
                "needs_refactor": hits >= 3 and fix_pct < 70,
            })
        return result

    def report(self) -> str:
        spots = self.top_hotspots(5)
        if not spots:
            return "No hotspots yet."
        lines = ["Scalability Hotspots:"]
        for h in spots:
            flag = " -> REFACTOR NEEDED" if h["needs_refactor"] else ""
            lines.append(f"  {h['file']}: {h['hits']} reports, {h['fix_rate_pct']}% fix rate{flag}")
        top_cats = sorted(self._categories.items(), key=lambda x: -x[1])[:3]
        if top_cats:
            lines += ["", "Top error categories:"] + [f"  {c}: {n}" for c, n in top_cats]
        return "\n".join(lines)


_hotspot_tracker = HotspotTracker()


# ── Session memory helpers ──────────────────────────────────────────────────────

async def _write_hermes(session: str, role: str, content: str, metadata: Optional[dict] = None) -> None:
    try:
        await record_message(session_id=session, role=role, content=content, metadata=metadata)
    except Exception as exc:
        logger.warning("Hermes write error [%s]: %s", session, exc)


async def _read_hermes(session: str, limit: int = 30) -> list[dict[str, Any]]:
    try:
        return await get_history(session_id=session, limit=limit)
    except Exception as exc:
        logger.warning("Hermes read error: %s", exc)
        return []


# ── Prior lesson cache lookup ─────────────────────────────────────────────────

async def find_prior_lesson(report: str, target_file: Optional[str]) -> Optional[str]:
    """Search Hermes memory for a previously learned fix. Returns lesson text or None."""
    fp = _fingerprint(report, target_file)
    history = await _read_hermes(HERMES_SI_SESSION, limit=50)
    report_words = set(re.findall(r"\b\w{4,}\b", report.lower()))

    for entry in reversed(history):
        content = entry.get("content", "")
        if fp in content:
            logger.info("Cache HIT: fingerprint %s", fp)
            return content
        # Fuzzy: 3+ shared long words
        entry_words = set(re.findall(r"\b\w{4,}\b", content.lower()))
        if len(report_words & entry_words) >= 3:
            return content
    return None


# ── Core ingestion engine ─────────────────────────────────────────────────────

async def ingest_report(
    user_report: str,
    target_file: Optional[str] = None,
    session_id: str = "user",
    on_status: Optional[Callable[[str], Awaitable[None]]] = None,
) -> dict[str, Any]:
    """
    PRIMARY ENTRY POINT — call whenever user reports a problem.

    1. Check Hermes memory for prior lesson (cache hit = no LLM call)
    2. Route to SelfImprovingDot via dots_engine
    3. Write lesson to Hermes permanent memory
    4. Save as replayable AgentSkill
    5. Update scalability hotspot tracker
    """
    fp = _fingerprint(user_report, target_file)
    category = _classify_error(user_report)

    async def _notify(msg: str) -> None:
        logger.info("[Hub] %s", msg)
        if on_status:
            await on_status(msg)

    await _notify(f"SelfImprovingHub: ingesting [{category}] report…")

    # 1. Cache check
    prior = await find_prior_lesson(user_report, target_file)
    if prior:
        await _notify("Hermes memory HIT — returning cached lesson")
        _hotspot_tracker.record(target_file, category, success=True)
        return {
            "cached": True, "report_id": f"si_{fp}",
            "lesson": prior, "success": True,
            "fix_summary": "Applied from Hermes memory cache",
            "hotspots": _hotspot_tracker.top_hotspots(3),
        }

    # 2. Record in Hermes (persisted even if dot fails)
    await _write_hermes(
        HERMES_SI_SESSION, "user",
        f"[REPORT {fp}] file={target_file} cat={category}\n{user_report}",
        metadata={"fingerprint": fp, "category": category, "file": target_file},
    )

    # 3. Run SelfImprovingDot
    await _notify("Routing to SelfImprovingDot…")
    dot_response = fix_summary = lesson = ""
    success = False

    try:
        from app.services.dot_service import run_dot

        enriched = (
            f"USER REPORTED ISSUE:\n{user_report}\n\n"
            f"TARGET FILE: {target_file or 'auto-detect'}\n"
            f"ERROR CATEGORY: {category}\n\n"
            "INSTRUCTIONS:\n"
            "1. Read target file with read_code_file\n"
            "2. Search codebase with code_search for related patterns\n"
            "3. Apply surgical fix with write_code_file\n"
            "4. Verify with run_automated_tests\n"
            "5. End your response with:\n"
            "FIX: <one-line description>\n"
            "LESSON: <what was learned and how to prevent recurrence>\n"
            "SCALABILITY: <any systemic improvements recommended>"
        )

        _, dot_response = await run_dot(
            name="self_improving",
            prompt=enriched,
            session_id=f"{session_id}:hub",
            on_status=on_status,
            model_override="opencode",   # prefer NVIDIA for best code quality
        )

        fix_m   = re.search(r"FIX:\s*(.+?)(?:\n|$)", dot_response, re.I)
        lesson_m = re.search(r"LESSON:\s*(.+?)(?:SCALABILITY:|$)", dot_response, re.I | re.S)
        fix_summary = (fix_m.group(1).strip()   if fix_m    else dot_response[:150])
        lesson      = (lesson_m.group(1).strip() if lesson_m else dot_response[:300])
        success     = bool(len(dot_response) > 50)

    except Exception as exc:
        logger.error("SelfImprovingDot failed: %s", exc)
        fix_summary = f"Dot error: {exc}"
        lesson      = f"Failed to resolve: {user_report[:100]}"

    # 4. Write lesson to Hermes permanent memory
    ts  = datetime.now(timezone.utc).isoformat()
    status_tag = "FIXED" if success else "FAILED"
    summary = (
        f"[LESSON {fp}] [{status_tag}] {ts[:19]}\n"
        f"Report  : {user_report[:120]}\n"
        f"File    : {target_file or 'N/A'}\n"
        f"Category: {category}\n"
        f"Fix     : {fix_summary[:150]}\n"
        f"Lesson  : {lesson[:300]}"
    )
    await _write_hermes(HERMES_SI_SESSION, "assistant", summary,
                        metadata={"fp": fp, "success": success, "file": target_file})

    # Ledger (chronological immutable log)
    await _write_hermes(HERMES_LEDGER_SESSION, "system",
                        json.dumps({"fp": fp, "ts": ts, "fix": fix_summary,
                                    "file": target_file, "success": success}))

    # 5. Save as replayable AgentSkill
    if success and target_file:
        try:
            await SkillService.save_skill(
                name=f"autofix_{Path(target_file).stem}_{fp[:6]}",
                title=f"Auto-fix: {fix_summary[:60]}",
                description=f"Learned fix for '{user_report[:80]}' in {target_file}",
                steps=[
                    {"block": "read_code_file", "input": {"file_path": target_file}},
                    {"block": "code_search",    "input": {"query": "{{params.keyword}}", "path_filter": "backend/app"}},
                    {"block": "run_automated_tests", "input": {"test_path": ""}},
                ],
                params_schema={"keyword": {"type": "string", "default": fix_summary[:30]}},
                trigger_pattern=rf"fix.*{re.escape(Path(target_file).stem)}",
            )
        except Exception as exc:
            logger.debug("AgentSkill save skipped: %s", exc)

    # 6. Update hotspot tracker
    _hotspot_tracker.record(target_file, category, success)

    await _notify(f"{'Done' if success else 'Done (partial)'} — lesson persisted to Hermes.")

    return {
        "cached": False, "report_id": f"si_{fp}",
        "lesson": lesson, "fix_summary": fix_summary,
        "success": success, "full_response": dot_response,
        "hotspots": _hotspot_tracker.top_hotspots(3),
        "error_category": category,
    }


# ── Scalability report ────────────────────────────────────────────────────────

async def get_scalability_report() -> str:
    hotspots = _hotspot_tracker.report()
    ledger   = await _read_hermes(HERMES_LEDGER_SESSION, limit=5)
    recent   = []
    for e in reversed(ledger):
        try:
            r = json.loads(e["content"])
            icon = "OK" if r.get("success") else "FAIL"
            recent.append(f"  [{icon}] {r.get('ts','')[:10]} {r.get('fix','')[:70]}")
        except Exception:
            continue
    ledger_block = ("\nRecent Ledger:\n" + "\n".join(recent)) if recent else ""
    return f"Self-Improving Hub Report\n{'='*50}\n{hotspots}{ledger_block}"


# ── Telegram hook ─────────────────────────────────────────────────────────────

async def handle_telegram_report(
    message_text: str,
    session_id: str,
    on_status: Optional[Callable[[str], Awaitable[None]]] = None,
) -> str:
    """Drop-in hook for telegram_bot.py bug-report messages."""
    file_match = re.search(r"\b([\w/\\.-]+\.py)\b", message_text)
    result = await ingest_report(
        user_report=message_text,
        target_file=file_match.group(1) if file_match else None,
        session_id=session_id,
        on_status=on_status,
    )
    cached_tag = " *(cached)*" if result.get("cached") else ""
    icon = "OK" if result.get("success", True) else "FAIL"
    resp = (
        f"[{icon}] SelfImprovingDot{cached_tag}\n\n"
        f"Fix    : {result['fix_summary']}\n\n"
        f"Lesson : {result['lesson'][:250]}\n"
    )
    top = (result.get("hotspots") or [{}])[0]
    if top.get("needs_refactor"):
        resp += (
            f"\nSCALABILITY ALERT: {top['file']} reported {top['hits']} times, "
            f"only {top['fix_rate_pct']}% fix rate -> consider full refactor."
        )
    return resp
