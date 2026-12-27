"""SQLAlchemy ORM models for the agent task runtime.

These tables are additive-only — they never drop or alter existing columns.
Migration is handled via create_all(checkfirst=True) in database.init_db().
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Boolean,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AgentTask(Base):
    """One row per delegated agent task."""

    __tablename__ = "agent_tasks"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: f"task_{uuid.uuid4().hex[:12]}")
    root_task_id: Mapped[str | None] = mapped_column(String, nullable=True)
    parent_task_id: Mapped[str | None] = mapped_column(String, nullable=True)
    project_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    agent_id: Mapped[str] = mapped_column(String, nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String, default="created", nullable=False)
    risk_class: Mapped[str] = mapped_column(String, default="medium", nullable=False)
    deadline_seconds: Mapped[int] = mapped_column(Integer, default=900)
    token_budget: Mapped[int] = mapped_column(Integer, default=12000)
    idempotency_key: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    restricted_data: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=datetime.utcnow, nullable=True)


class AgentTaskEvent(Base):
    """Append-only log of all state transitions and notable decisions."""

    __tablename__ = "agent_task_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String, ForeignKey("agent_tasks.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String, nullable=False)  # e.g. "status_changed", "error"
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AgentTaskAttempt(Base):
    """One row per execution attempt for a task."""

    __tablename__ = "agent_task_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String, ForeignKey("agent_tasks.id"), nullable=False, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    dot_execution_id: Mapped[str | None] = mapped_column(String, nullable=True)
    provider: Mapped[str | None] = mapped_column(String, nullable=True)
    model: Mapped[str | None] = mapped_column(String, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AgentArtifact(Base):
    """Durable artifact produced by a task — file reference with provenance."""

    __tablename__ = "agent_artifacts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: f"artifact_{uuid.uuid4().hex[:12]}")
    task_id: Mapped[str] = mapped_column(String, ForeignKey("agent_tasks.id"), nullable=False, index=True)
    artifact_type: Mapped[str] = mapped_column(String, nullable=False)  # e.g. "requirements_brief", "patch"
    file_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    checksum_sha256: Mapped[str | None] = mapped_column(String, nullable=True)
    sensitivity: Mapped[str] = mapped_column(String, default="internal")  # "public", "internal", "restricted"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

