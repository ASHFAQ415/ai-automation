"""Phase 4: Local editable memory store with strict secret refusal."""
from __future__ import annotations

from pathlib import Path

import pytest


def test_memory_crud_view_edit_delete(tmp_path: Path):
    from computer_use.memory import LocalMemoryStore

    store = LocalMemoryStore(tmp_path / "memory.sqlite")

    p1 = store.set_preference("default_output_format", "markdown")
    assert p1.kind == "preference"
    assert p1.value == "markdown"

    t1 = store.record_task_outcome(
        task_id="task-1",
        source="chibi_chat",
        status="SUCCEEDED",
        summary="Saved walk-in list to file.",
    )
    assert t1.kind == "task_outcome"

    all_entries = store.list_entries()
    assert len(all_entries) == 2
    assert len(store.list_entries(kind="preference")) == 1
    assert len(store.list_entries(kind="task_outcome")) == 1

    fetched = store.get_entry(p1.id)
    assert fetched is not None and fetched.value == "markdown"

    updated = store.update_entry(p1.id, "plain_text")
    assert updated.value == "plain_text"
    assert store.get_entry(p1.id).value == "plain_text"

    assert store.delete_entry(p1.id) is True
    assert store.get_entry(p1.id) is None
    assert store.delete_entry(p1.id) is False


@pytest.mark.parametrize(
    "key,val",
    [
        ("api_key", "not-empty"),
        ("user_password", "hunter2"),
        ("telegram_token", "12345"),
        ("otp_code", "482910"),
    ],
)
def test_memory_refuses_secret_keys(tmp_path: Path, key: str, val: str):
    from computer_use.memory import LocalMemoryStore, SecretRejectedError

    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    with pytest.raises(SecretRejectedError):
        store.set_preference(key, val)
    assert store.list_entries() == []


@pytest.mark.parametrize(
    "val",
    [
        "sk-1234567890abcdefghijklmnop",
        "gsk_1234567890abcdefghijklmnop",
        "ghp_1234567890abcdefghijklmnop",
        "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
        "-----BEGIN RSA PRIVATE KEY-----\nabc",
    ],
)
def test_memory_refuses_secret_values_on_write_and_edit(tmp_path: Path, val: str):
    from computer_use.memory import LocalMemoryStore, SecretRejectedError

    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    with pytest.raises(SecretRejectedError):
        store.set_preference("note", val)
    assert store.list_entries() == []

    # Edit path must also reject secret values.
    ok_entry = store.set_preference("safe_key", "safe value")
    with pytest.raises(SecretRejectedError):
        store.update_entry(ok_entry.id, val)
    assert store.get_entry(ok_entry.id).value == "safe value"


def test_pipeline_records_outcome_in_memory_and_skips_secrets(tmp_path: Path):
    from computer_use.memory import LocalMemoryStore
    from computer_use.pipeline import PipelineRequest, run_pipeline
    from computer_use.plan_executor import GeneralPlan
    from computer_use.stop_signal import StopSignal

    store = LocalMemoryStore(tmp_path / "memory.sqlite")
    req = PipelineRequest(
        source="cli",
        text="check unsupported",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
        task_id="p4b-1",
    )
    run_pipeline(
        req,
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        planner_fn=lambda _t: GeneralPlan(raw_command="x", steps=[], unsupported_clauses=["email it"]),
        memory_store=store,
    )
    entries = store.list_entries(kind="task_outcome")
    assert len(entries) == 1
    assert entries[0].key == "p4b-1"
    assert "UNSUPPORTED" in entries[0].value

    # Secret-bearing summary must be skipped without crashing run_pipeline.
    req2 = PipelineRequest(
        source="cli",
        text="bad",
        allowed_roots=[tmp_path],
        db_path=tmp_path / "state.sqlite",
        task_id="p4b-2",
    )
    res2 = run_pipeline(
        req2,
        stop_signal=StopSignal(flag_file=tmp_path / "STOP.flag"),
        planner_fn=lambda _t: GeneralPlan(
            raw_command="x",
            steps=[],
            unsupported_clauses=["send sk-1234567890abcdefghijklmnop"],
        ),
        memory_store=store,
    )
    assert res2.status == "UNSUPPORTED"
    assert len(store.list_entries(kind="task_outcome")) == 1

