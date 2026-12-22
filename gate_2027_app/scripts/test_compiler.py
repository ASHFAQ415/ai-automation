"""Quality & integrity tests for the GATE 2027 CS flashcard compiler."""
from __future__ import annotations

import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "public" / "data"
PATH_LEAK_RE = re.compile(r"(file:///|[A-Za-z]:\\Users\\|[A-Za-z]:\\New folder)")
BANNED_FRONT_PHRASES = (
    "starting with:",
    "recall the exact statement / formula related to",
    "[overview]",
    "define / explain: **weight",
    "define / explain: **note",
    "define / explain: **key point",
    "how to use this file",
    "this is the section that changed most",
    "what changed from 2026",
)


def test_manifest_exists_and_is_high_signal() -> None:
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["total_subjects"] == 10
    assert manifest["total_cards"] >= 2000, f"Expected >=2000 clean cards, got {manifest['total_cards']}"
    assert manifest["data_integrity"]["fabricated_pyqs"] == 0


def test_zero_garbage_or_meta_flashcards() -> None:
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    all_ids: set[str] = set()
    all_hashes: set[str] = set()
    required = {"id", "subject_id", "source_file", "section", "card_type", "front", "back", "hash"}

    for s in manifest["subjects"]:
        cards = json.loads((DATA_DIR / "cards" / f"{s['id']}.json").read_text(encoding="utf-8"))
        assert len(cards) >= 120, f"Subject {s['id']} has too few cards: {len(cards)}"
        assert len(cards) == s["card_count"]

        for c in cards:
            assert required.issubset(c.keys())
            low_f = c["front"].lower()
            for banned in BANNED_FRONT_PHRASES:
                assert banned not in low_f, f"Banned phrase '{banned}' found in: {c['front']}"
            assert c["back"].strip("* ").lower() not in ("weight", "note", "key point", "tip", "example")
            assert c["section"].lower() != "overview", f"Overview card leaked: {c['front']}"
            assert c["source_file"] == s["source_file"]
            assert c["id"] not in all_ids
            assert c["hash"] not in all_hashes
            assert not PATH_LEAK_RE.search(c["front"])
            assert not PATH_LEAK_RE.search(c["back"])
            all_ids.add(c["id"])
            all_hashes.add(c["hash"])

    assert len(all_ids) == manifest["total_cards"]


def test_sprint_has_all_46_days() -> None:
    sprint = json.loads((DATA_DIR / "sprint.json").read_text(encoding="utf-8"))
    assert len(sprint) == 46
    assert sprint[0]["id"] == "D1"
    assert sprint[-1]["id"] == "D46"
