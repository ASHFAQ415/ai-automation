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
