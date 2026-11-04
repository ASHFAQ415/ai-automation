"""Phase 1 Verification: Block Architecture, Registry, Side Effects, and Smoke Tests.

Validates that all Blocks adhere to strict schemas, safe defaults, alias resolution,
and side-effect safety ratings.
"""
from __future__ import annotations

import pytest
from typing import Any
from pydantic import BaseModel, ValidationError

from app.blocks import (
    BlockRegistry,
    SideEffect,
)
from app.database import AsyncSessionLocal, init_db
from app.models import Lead


# Explicit per-block overrides where default generation is insufficient (URLs, specific formats)
BLOCK_OVERRIDES: dict[str, dict[str, Any]] = {
    "web_search_query": {"query": "AI automation DAG"},  # Requires search query string
    "web_deep_read": {"url": "https://example.com/spec"},  # Requires valid URL string
    "ai_search_synthesize": {"question": "How does DAG execution work?"},  # Requires question string
    "growth_audit": {"target_path": "projects/sample"},  # Requires filesystem path
    "generate_sitemap": {"target_path": "projects/sample"},  # Requires filesystem path
    "setup_analytics": {"target_path": "projects/sample", "ga4_id": "G-SAMPLE123"},  # Requires path and GA4 measurement id
    "generate_aeo_reddit": {"target_path": "projects/sample"},  # Requires filesystem path
    "search_skills": {"query": "frontend development"},  # Requires search term
}


def _generate_sample_input(schema_cls: type[BaseModel], overrides: dict[str, Any] | None = None) -> BaseModel:
    """Generate typed valid sample input based on model schema and explicit overrides."""
    payload = dict(overrides or {})
    schema = schema_cls.model_json_schema()
    props = schema.get("properties", {})
    required = schema.get("required", [])

    for field_name in required:
        if field_name in payload:
            continue
        field_meta = props.get(field_name, {})
        ftype = field_meta.get("type", "string")
        if ftype == "string":
            payload[field_name] = "test_sample"
        elif ftype == "integer":
            payload[field_name] = 1
        elif ftype == "number":
            payload[field_name] = 1.0
        elif ftype == "boolean":
            payload[field_name] = True
        elif ftype == "array":
            payload[field_name] = []
        elif ftype == "object":
            payload[field_name] = {}
        else:
            payload[field_name] = "test"
    return schema_cls(**payload)


@pytest.mark.asyncio
async def test_all_registered_blocks_smoke_test_input():
    """Verify that EVERY registered block produces a valid test_input() or generated sample without schema crash."""
    blocks = BlockRegistry.all()
    assert len(blocks) >= 12, f"Expected at least 12 registered blocks, found {len(blocks)}"

    for block in blocks:
        sample_input = None
        try:
            sample_input = block.test_input()
        except ValidationError:
            # Block requires required fields; use schema generator with per-block override map
            overrides = BLOCK_OVERRIDES.get(block.id)
            sample_input = _generate_sample_input(block.input_schema, overrides)

        assert sample_input is not None, f"Block '{block.id}' returned None from test_input()"
        assert isinstance(sample_input, block.input_schema), (
            f"Block '{block.id}' test_input is not instance of {block.input_schema.__name__}"
        )


def test_alias_resolution():
    """Verify legacy tool names resolve correctly to canonical blocks."""
    b1 = BlockRegistry.get("get_lead_details")
    assert b1 is not None
    assert b1.id == "get_lead_detail"

    b2 = BlockRegistry.get("trigger_autonomous_build")
    assert b2 is not None
    assert b2.id == "trigger_build"

    b3 = BlockRegistry.get("system_telemetry")
    assert b3 is not None
    assert b3.id == "get_telemetry"


def test_strict_input_validation_forbids_hallucinated_fields():
    """Verify BlockInput raises ValidationError when LLM hallucinates non-existent arguments."""
    query_block = BlockRegistry.get("query_leads")
    assert query_block is not None

    # Valid input succeeds
    valid_input = query_block.input_schema(limit=5)
    assert valid_input.limit == 5

    # Hallucinated extra field raises ValidationError (extra="forbid")
    with pytest.raises(ValidationError):
        query_block.input_schema(limit=5, fake_hallucinated_param="malicious_payload")


def test_side_effect_classification():
    """Verify safety tagging on blocks."""
    irreversible_blocks = ["trigger_build", "approve_plan"]
    for b_id in irreversible_blocks:
        b = BlockRegistry.get(b_id)
        assert b is not None, f"Block {b_id} missing"
        assert b.side_effect == SideEffect.IRREVERSIBLE, f"Block {b_id} must be IRREVERSIBLE"

    read_blocks = ["query_leads", "get_lead_detail", "get_telemetry", "get_build_status", "get_revenue_summary", "lead_digest"]
    for b_id in read_blocks:
        b = BlockRegistry.get(b_id)
        assert b is not None, f"Block {b_id} missing"
        assert b.side_effect == SideEffect.READ, f"Block {b_id} must be READ"


@pytest.mark.asyncio
async def test_block_execution_lifecycle():
    """Test full execution of QueryLeadsBlock, GetDailyBriefBlock, and LeadDigestBlock."""
    await init_db()

    # Seed test lead
    async with AsyncSessionLocal() as db:
        test_lead = Lead(
            name="Block Lifecycle Test Lead",
            company="Block Tech",
            requirement="Automated reporting pipeline",
            budget="75,000",
            score=92,
            temperature="HOT",
            status="NEW",
        )
        db.add(test_lead)
        await db.commit()
        await db.refresh(test_lead)
        lead_id = test_lead.id

    # 1. Execute query_leads via registry
    res_query = await BlockRegistry.execute("query_leads", {"limit": 5})
    assert res_query.status.value == "completed"
    assert res_query.output["count"] >= 1

    # 2. Execute get_lead_detail via alias
    res_detail = await BlockRegistry.execute("get_lead_details", {"lead_id": lead_id})
    assert res_detail.status.value == "completed"
    assert res_detail.output["found"] is True
    assert res_detail.output["lead"]["id"] == lead_id

    # 3. Execute deterministic lead_digest
    res_digest = await BlockRegistry.execute("lead_digest", {"days": 7, "top_n": 3})
    assert res_digest.status.value == "completed"
    assert "Lead Digest" in res_digest.output["report"]

    # 4. Execute get_daily_brief
    res_brief = await BlockRegistry.execute("get_daily_brief", {})
    assert res_brief.status.value == "completed"
    assert "Daily Operations Brief" in res_brief.output["summary"]
