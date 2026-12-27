"""Layer 2 — Controller, External SQLite State, Hash-Chained Audit & L5 Recovery."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from contracts.audit_chain import HashChainedAudit
from contracts.events import AuditEvent
from computer_use.executor import execute_action
from computer_use.models import GoalState, ProposedAction, REQUIRES_APPROVAL_TIERS, VerificationResult
from computer_use.perception import observe, wrap_untrusted_observation
from computer_use.policy import ACTION_RISK_TABLE, evaluate_policy
from computer_use.stop_signal import StopSignal
from computer_use.verifier import verify_outcome


class ComputerUseController:
    """Orchestrates observe -> policy -> stop-check -> execute -> verify with SQLite state."""

    MAX_REPEAT_FAILURES = 3

    def __init__(
        self,
        db_path: Path,
        allowed_roots: list[Path],
        stop_signal: StopSignal | None = None,
        hmac_secret: bytes | None = None,
        dry_run: bool = True,
        audit_hmac_key: bytes | None = None,
        audit_anchor_path: Path | None = None,
    ) -> None:
        self.db_path = db_path
        self.allowed_roots = allowed_roots
        self.stop_signal = stop_signal or StopSignal()
        self._hmac_secret = hmac_secret
        self.dry_run = dry_run
        self.audit = HashChainedAudit(
            db_path=db_path,
            table_name="cu_audit",
            hmac_key=audit_hmac_key,
            anchor_path=audit_anchor_path,
        )
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS cu_goals ("
                "goal_id TEXT PRIMARY KEY, goal_text TEXT, status TEXT, "
                "steps_completed INTEGER, failures INTEGER, repeat_failures INTEGER, "
                "unsaved_work INTEGER, last_error TEXT, last_checkpoint TEXT)"
            )

    def _save_goal(self, g: GoalState) -> None:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO cu_goals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    g.goal_id,
                    g.goal_text,
                    g.status,
                    g.steps_completed,
                    g.failures,
                    g.repeat_failures,
                    int(g.unsaved_work),
                    g.last_error,
                    g.last_checkpoint,
                ),
            )

    def get_goal(self, goal_id: str) -> GoalState | None:
        with sqlite3.connect(str(self.db_path)) as conn:
            row = conn.execute("SELECT * FROM cu_goals WHERE goal_id = ?", (goal_id,)).fetchone()
        if not row:
            return None
        return GoalState(
            goal_id=row[0],
            goal_text=row[1],
            status=row[2],
            steps_completed=row[3],
            failures=row[4],
            repeat_failures=row[5],
            unsaved_work=bool(row[6]),
            last_error=row[7],
            last_checkpoint=row[8],
        )

    def run_step(
        self,
        goal: GoalState,
        action: ProposedAction,
        approval_token: str | None = None,
        dry_run: bool | None = None,
    ) -> VerificationResult:
        effective_dry_run = self.dry_run if dry_run is None else dry_run

        if goal.repeat_failures >= self.MAX_REPEAT_FAILURES:
            goal.status = "FAILED"
            msg = f"Circuit breaker: {goal.repeat_failures} consecutive identical failures; escalating to user."
            goal.last_error = msg
            self._save_goal(goal)
            return VerificationResult(verified=False, reason=msg)

        goal.status = "RUNNING"
        self._save_goal(goal)

        snap = observe(self.allowed_roots[0], active_app=action.target_app)
        _ = wrap_untrusted_observation(snap)
        self.audit.append(
            goal.goal_id,
            AuditEvent.CU_ACTION_PROPOSED.value,
            action.model_used,
            {"app": snap.active_app, "type": action.action_type, "task_id": action.task_id, "step_id": action.step_id},
        )

        decision = evaluate_policy(
            action=action,
            allowed_roots=self.allowed_roots,
            stop_signal=self.stop_signal,
            dry_run=effective_dry_run,
            approval_token=approval_token,
            secret=self._hmac_secret,
            db_path=self.db_path,
        )
        if not decision.allowed:
            goal.status = "STOPPED" if self.stop_signal.is_stopped() else "FAILED"
            goal.failures += 1
            goal.repeat_failures = (goal.repeat_failures + 1) if goal.last_error == decision.reason else 1
            goal.last_error = decision.reason
            self._save_goal(goal)
            ev = AuditEvent.CU_STOP_TRIGGERED.value if self.stop_signal.is_stopped() else AuditEvent.WRITE_DENIED.value
            # Never log raw token; log only nonce + digest
            self.audit.append(
                goal.goal_id,
                ev,
                action.model_used,
                {
                    "reason": decision.reason,
                    "error_code": decision.error_code,
                    "nonce": decision.token_nonce,
                    "digest": decision.action_digest,
                },
            )
            return VerificationResult(verified=False, reason=decision.reason)

        exec_res = execute_action(action, decision, stop_signal=self.stop_signal)
        self.audit.append(
            goal.goal_id,
            AuditEvent.WRITE_DRY_RUN.value if exec_res.dry_run else AuditEvent.CU_ACTION_EXECUTED.value,
            action.model_used,
            {"detail": exec_res.detail, "nonce": decision.token_nonce, "digest": decision.action_digest},
        )

        ver = verify_outcome(action, exec_res)
        if ver.verified:
            goal.status = "VERIFIED"
            goal.steps_completed += 1
            goal.repeat_failures = 0
            goal.last_error = None
            goal.last_checkpoint = f"step_{goal.steps_completed}"
            self.audit.append(goal.goal_id, AuditEvent.CU_ACTION_VERIFIED.value, action.model_used, ver.evidence)
        else:
            goal.status = "STOPPED" if self.stop_signal.is_stopped() else "FAILED"
            goal.failures += 1
            goal.repeat_failures = (goal.repeat_failures + 1) if goal.last_error == ver.reason else 1
            goal.last_error = ver.reason
        self._save_goal(goal)
        return ver

    def run_step_with_recovery(
        self,
        goal: GoalState,
        action: ProposedAction,
        approval_token: str | None = None,
        dry_run: bool | None = None,
        max_retries: int = 1,
    ) -> VerificationResult:
        """L5 recovery: retry ONLY non-mutating READ_ONLY steps; mutating steps require fresh approval."""
        res = self.run_step(goal, action, approval_token=approval_token, dry_run=dry_run)
        is_mutating = action.mutating or (ACTION_RISK_TABLE.get(action.action_type) in REQUIRES_APPROVAL_TIERS)
        if is_mutating:
            return res
        attempts = 0
        while (
            not res.verified
            and attempts < max_retries
            and not self.stop_signal.is_stopped()
            and goal.repeat_failures < self.MAX_REPEAT_FAILURES
        ):
            attempts += 1
            res = self.run_step(goal, action, approval_token=approval_token, dry_run=dry_run)
        return res
