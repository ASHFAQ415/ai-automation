"""Tests for Extensible Multi-Model LLM Provider Layer.

Verifies provider abstraction, custom model support, DeepSeek/Nvidia integration,
and <think> token stripping.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock

from app.services.llm_provider import (
    DeepSeekProvider,
    NvidiaProvider,
    LLMProviderRegistry,
    llm_registry,
    strip_thinking_tokens,
)


def test_thinking_token_stripping():
    """Verify reasoning thoughts from Qwen3/DeepSeek are stripped cleanly."""
    raw = "<think>Let me analyze this user inquiry step by step...</think>Here is the final answer."
    assert strip_thinking_tokens(raw) == "Here is the final answer."

    raw_multiline = """<think>
    Step 1: Check leads
    Step 2: Calculate metrics
    </think>
    Telemetry report is ready."""
    assert strip_thinking_tokens(raw_multiline) == "Telemetry report is ready."


def test_provider_registration_and_configuration():
    """Verify default providers in registry and custom registration."""
    providers = llm_registry.list_available()
    assert "ollama" in providers

    # DeepSeek provider with key
    ds = DeepSeekProvider(api_key="sk-test-deepseek-key")
    assert ds.is_configured() is True
    assert ds.provider_id == "deepseek"

    # Nvidia provider with key
    nv = NvidiaProvider(api_key="nvapi-test-nvidia-key")
    assert nv.is_configured() is True
    assert nv.provider_id == "nvidia"


@pytest.mark.asyncio
async def test_multi_provider_fallback_cascade(monkeypatch):
    """Verify fallback executes from failing provider to succeeding provider."""
    from unittest.mock import MagicMock

    # Clear environment variables so test does not depend on ambient keys
    for k in ["GROQ_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY", "BYTEZ_API_KEY", "DEEPSEEK_API_KEY"]:
        monkeypatch.delenv(k, raising=False)

    registry = LLMProviderRegistry()
    registry._providers.clear()

    # Mock provider 1 (Failing Groq)
    mock_groq = AsyncMock()
    mock_groq.provider_id = "groq"
    mock_groq.name = "Mock Groq"
    mock_groq.is_configured = MagicMock(return_value=True)
    mock_groq.generate.side_effect = RuntimeError("Groq connection refused")
    registry.register(mock_groq)

    # Mock provider 2 (Succeeding DeepSeek)
    mock_ds = AsyncMock()
    mock_ds.provider_id = "deepseek"
    mock_ds.name = "Mock DeepSeek"
    mock_ds.is_configured = MagicMock(return_value=True)
    mock_ds.generate.return_value = "Response from DeepSeek API"
    registry.register(mock_ds)

    result = await registry.generate_with_fallback(prompt="Test prompt")
    assert result == "Response from DeepSeek API"
    mock_groq.generate.assert_called_once()
    mock_ds.generate.assert_called_once()
