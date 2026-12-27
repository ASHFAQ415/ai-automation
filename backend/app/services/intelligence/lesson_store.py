"""Lesson Store — Structured Failure and Success Patterns.

Maintains durable feedback loops from successful and failed outcomes:
- Records specific mistakes or anti-patterns and their verified playbooks
- Tracks application counts to measure real-world prevention effectiveness
- Scopes by context types: architecture, ui_craft, testing, security, api
- Validation states: draft -> verified -> deprecated
"""
from __future__ import annotations

import logging
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

logger = logging.getLogger("lesson_store")


@dataclass
class Lesson:
    """A verified organizational or architectural engineering lesson."""

    id: str
    title: str
    context_type: str  # e.g., "architecture", "ui_craft", "testing", "security", "api"
    scenario: str
    mistake_or_pattern: str
    prevention_or_playbook: str
    severity: str = "medium"  # "low", "medium", "critical"
    status: str = "verified"  # "draft", "verified", "deprecated"
    times_applied: int = 0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LessonStore:
    """Repository of operational lessons learned."""

    def __init__(self) -> None:
        self._lessons: dict[str, Lesson] = {}
        self._seed_default_lessons()

    def record_lesson(
        self,
        title: str,
        context_type: str,
        scenario: str,
        mistake_or_pattern: str,
        prevention_or_playbook: str,
        severity: str = "medium",
        status: str = "verified",
        metadata: Optional[dict[str, Any]] = None,
        lesson_id: Optional[str] = None,
    ) -> Lesson:
        """Add a new lesson to the knowledge bank."""
        lid = lesson_id or f"lsn_{uuid.uuid4().hex[:12]}"
        now = time.time()
        lesson = Lesson(
            id=lid,
            title=title.strip(),
            context_type=context_type.strip().lower(),
            scenario=scenario.strip(),
            mistake_or_pattern=mistake_or_pattern.strip(),
            prevention_or_playbook=prevention_or_playbook.strip(),
            severity=severity.lower(),
            status=status.lower(),
            times_applied=0,
            created_at=now,
            updated_at=now,
            metadata=metadata or {},
        )
        self._lessons[lid] = lesson
        logger.info("Recorded lesson: %s [%s] (%s)", lid, lesson.context_type, lesson.severity)
        return lesson

    def find_lessons(
        self,
        context_type: Optional[str] = None,
        query: str = "",
        min_severity: Optional[str] = None,
        status: str = "verified",
        limit: int = 20,
    ) -> list[Lesson]:
        """Search lessons by context, query keywords, severity, and status."""
        severity_rank = {"low": 1, "medium": 2, "critical": 3}
        min_rank = severity_rank.get((min_severity or "low").lower(), 1)
        tokens = [t.lower() for t in re.findall(r"\w+", query)] if query else []
        norm_context = context_type.strip().lower() if context_type else None

        matched: list[tuple[float, Lesson]] = []
        for lsn in self._lessons.values():
            if status and lsn.status != status:
                continue
            if norm_context and lsn.context_type != norm_context:
                continue
            if severity_rank.get(lsn.severity, 1) < min_rank:
                continue

            score = float(severity_rank.get(lsn.severity, 1))
            if tokens:
                search_space = f"{lsn.title} {lsn.scenario} {lsn.mistake_or_pattern} {lsn.prevention_or_playbook}".lower()
                matches = sum(1 for tok in tokens if tok in search_space)
                if matches == 0:
                    continue
                score += matches * 2.0

            matched.append((score, lsn))

        matched.sort(key=lambda x: (x[0], x[1].times_applied), reverse=True)
        return [lsn for _, lsn in matched[:limit]]

    def apply_lesson(self, lesson_id: str) -> bool:
        """Record that a lesson was applied in practice (increments counter)."""
        lsn = self._lessons.get(lesson_id)
        if not lsn:
            return False
        lsn.times_applied += 1
        lsn.updated_at = time.time()
        return True

    def deprecate_lesson(self, lesson_id: str) -> bool:
        """Mark a lesson as deprecated when underlying architecture obsoletes it."""
        lsn = self._lessons.get(lesson_id)
        if not lsn:
            return False
        lsn.status = "deprecated"
        lsn.updated_at = time.time()
        return True

    def stats(self) -> dict[str, Any]:
        """Return summary metrics for the lesson repository."""
        contexts: dict[str, int] = {}
        for lsn in self._lessons.values():
            contexts[lsn.context_type] = contexts.get(lsn.context_type, 0) + 1

        return {
            "total_lessons": len(self._lessons),
            "verified_lessons": sum(1 for l in self._lessons.values() if l.status == "verified"),
            "total_applications": sum(l.times_applied for l in self._lessons.values()),
            "contexts": contexts,
        }

    def _seed_default_lessons(self) -> None:
        """Seed verified lessons learned from platform development history."""
        self.record_lesson(
            title="Never Bypass run_dot Atomic Boundary",
            context_type="architecture",
            scenario="Direct execution of block tools outside run_dot() leads to unmonitored execution.",
            mistake_or_pattern="Calling execute_block directly in routers or background tasks without Dot trace tracking.",
            prevention_or_playbook="Always route dot actions through run_dot() in app/services/dot_service.py.",
            severity="critical",
            status="verified",
            lesson_id="lsn_arch_run_dot",
        )
        self.record_lesson(
            title="Additive Database Schema Migrations Only",
            context_type="database",
            scenario="Database migration during production deployment.",
            mistake_or_pattern="Executing DROP TABLE, DROP COLUMN, or destructive schema changes without fallback.",
            prevention_or_playbook="All SQLite/Postgres schema changes must be strictly additive. Use expand-contract pattern.",
            severity="critical",
            status="verified",
            lesson_id="lsn_db_additive_only",
        )
        self.record_lesson(
            title="Enforce 4px Scale On Web Spacing",
            context_type="ui_craft",
            scenario="AI-generated frontend containing arbitrary Tailwind brackets like mt-[13px].",
            mistake_or_pattern="Scattering un-snapped pixel values across components creates visual disarray and AI-slop signature.",
            prevention_or_playbook="Snap all padding, margins, and gaps to the 4px token scale [4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128].",
            severity="medium",
            status="verified",
            lesson_id="lsn_ui_4px_grid",
        )
        self.record_lesson(
            title="Never Generate Placeholder Code or Dummy Skeletons",
            context_type="engineering",
            scenario="Generating deliverable code files for client projects.",
            mistake_or_pattern="Leaving 'TODO: implement later', mock test buttons, or unstyled empty HTML files.",
            prevention_or_playbook="Every project deliverable must pass static verification and include working main.py, index.html, requirements.txt, run_local.bat.",
            severity="critical",
            status="verified",
            lesson_id="lsn_eng_no_dummy_code",
        )

