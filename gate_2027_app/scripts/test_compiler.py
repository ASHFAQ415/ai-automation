"""Verification tests for the GATE 2027 deterministic flashcard compiler."""
from __future__ import annotations

import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "public" / "data"
PATH_LEAK_RE = re.compile(r"(file:///|[A-Za-z]:\\Users\\|[A-Za-z]:\\New folder)")


def test_manifest_exists_and_meets_card_target() -> None:
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["total_subjects"] == 10
    assert manifest["total_cards"] >= 5000, f"Expected >=5000 cards, got {manifest['total_cards']}"
    assert manifest["data_integrity"]["fabricated_pyqs"] == 0


def test_every_subject_deck_is_valid_and_unique() -> None:
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    all_ids: set[str] = set()
    all_hashes: set[str] = set()
    required = {"id", "subject_id", "source_file", "section", "card_type", "front", "back", "hash"}

    for s in manifest["subjects"]:
        cards_path = DATA_DIR / "cards" / f"{s['id']}.json"
        notes_path = DATA_DIR / "notes" / f"{s['id']}.json"
        assert cards_path.exists(), f"Missing {cards_path}"
        assert notes_path.exists(), f"Missing {notes_path}"

        cards = json.loads(cards_path.read_text(encoding="utf-8"))
        assert len(cards) > 100, f"Subject {s['id']} has too few cards: {len(cards)}"
        assert len(cards) == s["card_count"]

        for c in cards:
            assert required.issubset(c.keys())
            assert c["front"].strip() and c["back"].strip()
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
