"""Task 7: Tests for Unicode safety and personal-path CI validators."""
from __future__ import annotations

from pathlib import Path

from scripts.ci.check_no_personal_paths import find_leaks
from scripts.ci.check_unicode_safety import main as unicode_main
from scripts.ci.check_unicode_safety import scan_text

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_unicode_scanner_catches_zwsp_and_bidi_override() -> None:
    bad = "safe\u200btext\nadmin\u202ehidden"
    findings = scan_text(bad)
    codes = [c for _ln, _col, c in findings]
    assert "U+200B" in codes
    assert "U+202E" in codes


def test_unicode_scanner_passes_clean_text(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "clean.py").write_text("x = 'hello world'\n", encoding="utf-8")
    monkeypatch.setenv("UNICODE_SCAN_ROOT", str(tmp_path))
    assert unicode_main([]) == 0


def test_unicode_scanner_fails_on_dirty_file(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "bad.py").write_text("x = 'hi\u202e'\n", encoding="utf-8")
    monkeypatch.setenv("UNICODE_SCAN_ROOT", str(tmp_path))
    assert unicode_main([]) == 1


def test_personal_path_scanner_flags_real_and_allows_placeholders() -> None:
    assert find_leaks("C:\\Users\\username\\project") == []
    assert find_leaks("/Users/example/app") == []
    assert find_leaks("C:\\Users\\Alice\\secret.txt") == ["C:\\Users\\Alice"]
    assert find_leaks("/Users/alice/app") == ["/Users/alice"]
    assert find_leaks("see file:///C:/Users/alice/doc.md") != []


def test_project_soul_has_no_personal_paths() -> None:
    soul = (REPO_ROOT / "PROJECT_SOUL.md").read_text(encoding="utf-8")
    assert find_leaks(soul) == []
