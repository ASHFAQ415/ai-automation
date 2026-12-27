"""Phase 2: Capability contract tests (registry metadata, zero-edit extensibility, Dot wrappers)."""
from __future__ import annotations

from pathlib import Path

from computer_use.tools.registry import TOOL_REGISTRY, render_capability_manifest


def test_every_registered_tool_declares_full_contract():
    """Every tool in TOOL_REGISTRY must declare output_schema, verify, undo, timeout, and test_ref."""
    assert len(TOOL_REGISTRY) >= 17
    for name, spec in TOOL_REGISTRY.items():
        assert hasattr(spec, "output_schema") and spec.output_schema is not None, f"{name} missing output_schema"
        assert getattr(spec, "verify_description", "").strip(), f"{name} missing verify_description"
        assert getattr(spec, "undo_strategy", "").strip(), f"{name} missing undo_strategy"
        assert getattr(spec, "timeout_s", 0) > 0, f"{name} missing positive timeout_s"
        assert getattr(spec, "test_ref", "").strip(), f"{name} missing test_ref"
        assert isinstance(getattr(spec, "mutating", None), bool), f"{name} missing bool mutating"


def test_capability_manifest_surfaces_contract_metadata():
    manifest = render_capability_manifest()
    assert "timeout=" in manifest
    assert "undo=" in manifest
    assert "verify=" in manifest
