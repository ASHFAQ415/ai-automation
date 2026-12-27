"""Tests for Enhanced Dots Capabilities (Chief of Staff, Batches 1-3, last30days, anatomy, marketingskills)."""
from __future__ import annotations

import pytest

from app.services.dots_engine import (
    DOTS,
    FAST_PATH_PATTERNS,
    classify_intent,
)


class TestEnhancedDotsRouting:
    """Test routing of new slash commands and fast-path phrases to existing Dots."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "query,expected_dot",
        [
            # Chief of Staff -> intelligence
            ("/chief-of-staff", "intelligence"),
            ("/cos", "intelligence"),
            ("/staff", "intelligence"),
            ("chief of staff convene board meeting", "intelligence"),
            ("chief-staff coordinate advisors", "intelligence"),
            ("board meeting on company pivot", "intelligence"),

            # Forensics -> investigator
            ("/forensics", "investigator"),
            ("/agent-forensics", "investigator"),

            # Red-Green Proof -> tester
            ("/red-green", "tester"),

            # Secrets -> cso
            ("/secrets", "cso"),

            # last30days -> search
            ("/last30days", "search"),
            ("last30days search Peter Steinberger", "search"),
            ("last 30 days signal on anthropic", "search"),

            # Anatomy -> spatial
            ("/anatomy", "spatial"),
            ("anatomy isometric svg explainer", "spatial"),
            ("isometric diagram of rocket engine", "spatial"),

            # Ops human-gate & receipts
            ("/human-gate", "ops"),
            ("/receipts", "ops"),
        ],
    )
    async def test_routing_to_enhanced_dots(self, query: str, expected_dot: str) -> None:
        target = await classify_intent(query)
        assert target == expected_dot, f"Query '{query}' expected to route to '{expected_dot}', got '{target}'"


class TestEnhancedDotsPersonas:
    """Verify that enhanced capabilities and standards are recorded in Dot personas."""

    def test_intelligence_has_chief_of_staff(self) -> None:
        dot = DOTS["intelligence"]
        assert "Chief of Staff" in dot.title
        assert "decision complexity scoring" in dot.persona.lower()
        assert "boardroom protocol" in dot.persona.lower()
        assert "loop prevention" in dot.persona.lower()
        assert "two-layer decision memory" in dot.persona.lower()

    def test_cso_has_security_auditor_and_secrets(self) -> None:
        dot = DOTS["cso"]
        assert "skill-security-auditor" in dot.persona
        assert "env-secrets-manager" in dot.persona
        assert "ai-security" in dot.persona

    def test_investigator_has_agent_run_forensics(self) -> None:
        dot = DOTS["investigator"]
        assert "agent-run-forensics" in dot.persona
        assert "self-eval" in dot.persona

    def test_tester_has_red_green_proof(self) -> None:
        dot = DOTS["tester"]
        assert "red-green-proof" in dot.persona
        assert "api-test-suite-builder" in dot.persona

    def test_github_dev_has_commit_craft(self) -> None:
        dot = DOTS["github_dev"]
        assert "commit-craft" in dot.persona

    def test_search_has_last30days(self) -> None:
        dot = DOTS["search"]
        assert "last30days" in dot.persona

    def test_spatial_has_anatomy(self) -> None:
        dot = DOTS["spatial"]
        assert "anatomy" in dot.persona.lower()
        assert "isometric" in dot.persona.lower()

    def test_growth_has_marketingskills(self) -> None:
        dot = DOTS["growth"]
        assert "Corey Haines" in dot.persona
        assert "cro" in dot.persona.lower()

    def test_ops_has_human_gate(self) -> None:
        dot = DOTS["ops"]
        assert "human-gate" in dot.persona
        assert "agent-decision-receipts" in dot.persona
