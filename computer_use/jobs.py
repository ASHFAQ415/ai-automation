"""Phase 0 Jobs & Job Steps persistence + crash recovery state machine."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path


class JobState(str, Enum):
    QUEUED = "QUEUED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    INTERRUPTED = "INTERRUPTED"


class JobStore:
    """SQLite persistence for background jobs and step-level crash recovery."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._init_tables()

    def _init_tables(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS jobs ("
                "id TEXT PRIMARY KEY, state TEXT NOT NULL, plan_digest TEXT NOT NULL, "
                "goal_text TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, "
                "error_code TEXT, error_detail TEXT)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS job_steps ("
                "job_id TEXT NOT NULL, step_id TEXT NOT NULL, state TEXT NOT NULL, "
                "attempt INTEGER NOT NULL DEFAULT 0, action_digest TEXT NOT NULL, "
                "result_ref TEXT, error_detail TEXT, "
                "PRIMARY KEY (job_id, step_id))"
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def create_job(self, job_id: str, plan_digest: str, goal_text: str, state: JobState = JobState.AWAITING_APPROVAL) -> None:
        now = self._now()
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT INTO jobs (id, state, plan_digest, goal_text, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (job_id, state.value, plan_digest, goal_text, now, now),
            )

    def set_job_state(self, job_id: str, state: JobState, error_code: str | None = None, error_detail: str | None = None) -> None:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "UPDATE jobs SET state = ?, updated_at = ?, error_code = ?, error_detail = ? WHERE id = ?",
                (state.value, self._now(), error_code, error_detail, job_id),
            )

    def upsert_step(self, job_id: str, step_id: str, state: JobState, attempt: int, action_digest: str, result_ref: str | None = None, error_detail: str | None = None) -> None:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO job_steps (job_id, step_id, state, attempt, action_digest, result_ref, error_detail) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (job_id, step_id, state.value, attempt, action_digest, result_ref, error_detail),
            )

    def get_job(self, job_id: str) -> dict | None:
        with sqlite3.connect(str(self.db_path)) as conn:
            row = conn.execute(
                "SELECT id, state, plan_digest, goal_text, created_at, updated_at, error_code, error_detail FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        if not row:
            return None
        keys = ("id", "state", "plan_digest", "goal_text", "created_at", "updated_at", "error_code", "error_detail")
        return dict(zip(keys, row))

    def recover_interrupted_jobs(self) -> list[str]:
        """On restart, mark any RUNNING jobs as INTERRUPTED (never auto-resume mutating work)."""
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            rows = conn.execute("SELECT id FROM jobs WHERE state = ?", (JobState.RUNNING.value,)).fetchall()
            ids = [r[0] for r in rows]
            if ids:
                conn.execute(
                    "UPDATE jobs SET state = ?, updated_at = ?, error_detail = ? WHERE state = ?",
                    (JobState.INTERRUPTED.value, self._now(), "Worker stopped while RUNNING; awaiting user decision.", JobState.RUNNING.value),
                )
            conn.commit()
            return ids
