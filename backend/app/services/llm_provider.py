"""Extensible Multi-Model LLM Provider Layer for Hermes & Dots Agents.

Supports:
- Local Ollama (Qwen, DeepSeek-R1, Llama 3)
- Groq Cloud API
- DeepSeek API (deepseek-chat, deepseek-reasoner)
- NVIDIA NIM API (Llama 3.1 70B, Mixtral, etc.)
- OpenCode + NVIDIA relay (opencode.ai → NVIDIA NIM, via nvapi key)
- Generic OpenAI-Compatible Endpoints
"""
from __future__ import annotations

import logging
import os
import re
from abc import ABC, abstractmethod
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger("llm_provider")


def strip_thinking_tokens(text: str) -> str:
    """Strip Qwen3 / DeepSeek <think>...</think> internal reasoning tokens."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


class BaseLLMProvider(ABC):
    """Abstract interface for all LLM providers."""

    provider_id: str
    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if this provider is available and configured."""
        ...

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        """Generate response from provider."""
        ...


class OllamaProvider(BaseLLMProvider):
    """Local Ollama instance on RTX 3050 (e.g. qwen3:4b, deepseek-r1)."""

    provider_id = "ollama"
    name = "Local Ollama (RTX 3050)"

    def __init__(self, base_url: Optional[str] = None, default_model: Optional[str] = None):
        self.base_url = (base_url or getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")).replace("/v1", "").rstrip("/")
        self.default_model = default_model or getattr(settings, "OLLAMA_MODEL", "qwen3:4b")

    def is_configured(self) -> bool:
        return True  # Local endpoint is always eligible to try

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        target_model = model or self.default_model or "qwen3:4b"
        models_to_try = [target_model]

        timeout_cfg = httpx.Timeout(connect=2.5, read=90.0, write=10.0, pool=5.0)
        async with httpx.AsyncClient(timeout=timeout_cfg) as client:
            for m in models_to_try:
                try:
                    payload = {
                        "model": m,
                        "prompt": f"{system_prompt}\n\n{prompt}" if system_prompt else prompt,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens,
                        },
                    }
                    resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                    if resp.status_code == 200:
                        raw = resp.json().get("response", "").strip()
                        return strip_thinking_tokens(raw)
                    logger.debug("Ollama model %s returned status %s", m, resp.status_code)
                except Exception as e:
                    logger.debug("Ollama model %s failed: %s", m, e)

        raise RuntimeError(f"All Ollama models failed on {self.base_url}")


class GroqProvider(BaseLLMProvider):
    """Groq Cloud API provider with model cascade."""

    provider_id = "groq"
    name = "Groq Cloud"

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None):
        self.api_key = api_key or getattr(settings, "GROQ_API_KEY", "") or os.getenv("GROQ_API_KEY", "")
        self.default_model = default_model or getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b") or "openai/gpt-oss-120b"

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        if not self.is_configured():
            raise RuntimeError("Groq API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        candidate_models = []
        for cand in [model or self.default_model, "openai/gpt-oss-120b", "openai/gpt-oss-20b"]:
            if cand and cand not in candidate_models and not cand.startswith("qwen/"):
                candidate_models.append(cand)
        models_to_try = candidate_models

        for m in models_to_try:
            try:
                limit = min(max_tokens, 1000) if "qwen" in m.lower() else min(max_tokens, 4096)
                payload = {
                    "model": m,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": limit,
                }
                async with httpx.AsyncClient(timeout=45.0) as client:
                    resp = await client.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers)
                    if resp.status_code == 200:
                        choice = resp.json()["choices"][0]["message"]
                        raw = choice.get("content", "").strip() or choice.get("reasoning", "").strip()
                        return strip_thinking_tokens(raw)
                    elif resp.status_code == 429:
                        logger.warning("Groq rate limit (429) on %s, trying next model", m)
                        continue
                    else:
                        logger.warning("Groq %s returned %s: %s", m, resp.status_code, resp.text[:100])
            except Exception as e:
                logger.warning("Groq model %s failed: %s", m, e)

        raise RuntimeError("All Groq models failed")


class DeepSeekProvider(BaseLLMProvider):
    """DeepSeek API / OpenRouter DeepSeek Provider."""

    provider_id = "deepseek"
    name = "DeepSeek API"

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, default_model: Optional[str] = None):
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY", "") or getattr(settings, "DEEPSEEK_API_KEY", "")
        self.base_url = (base_url or os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")).rstrip("/")
        self.default_model = default_model or os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        if not self.is_configured():
            raise RuntimeError("DeepSeek API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            if resp.status_code == 200:
                choice = resp.json()["choices"][0]["message"]
                raw = choice.get("content", "").strip() or choice.get("reasoning_content", "").strip()
                return strip_thinking_tokens(raw)
            raise RuntimeError(f"DeepSeek returned HTTP {resp.status_code}: {resp.text[:120]}")


class NvidiaProvider(BaseLLMProvider):
    """NVIDIA NIM (Inference Microservice) Provider."""

    provider_id = "nvidia"
    name = "NVIDIA NIM"

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None):
        self.api_key = api_key or os.getenv("NVIDIA_API_KEY", "") or getattr(settings, "NVIDIA_API_KEY", "")
        self.base_url = "https://integrate.api.nvidia.com/v1"
        self.default_model = default_model or os.getenv("NVIDIA_MODEL", "meta/llama-3.1-70b-instruct")

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        if not self.is_configured():
            raise RuntimeError("NVIDIA API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            if resp.status_code == 200:
                raw = resp.json()["choices"][0]["message"].get("content", "").strip()
                return strip_thinking_tokens(raw)
            raise RuntimeError(f"NVIDIA NIM returned HTTP {resp.status_code}: {resp.text[:120]}")


class OpenRouterProvider(BaseLLMProvider):
    """OpenRouter Cloud Provider with multi-model cascade and dual-key rotation."""

    provider_id = "openrouter"
    name = "OpenRouter Cloud"

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None):
        # Primary key: passed in, or env OPENROUTER_API_KEY, or settings
        primary = api_key or os.getenv("OPENROUTER_API_KEY", "") or getattr(settings, "OPENROUTER_API_KEY", "")
        # Secondary key: env OPENROUTER_API_KEY_2, or settings — rotated to on 401/429/exhaustion
        secondary = os.getenv("OPENROUTER_API_KEY_2", "") or getattr(settings, "OPENROUTER_API_KEY_2", "")
        # Build key list: primary first, secondary second (deduplicated, non-empty only)
        seen: set[str] = set()
        self._api_keys: list[str] = []
        for k in (primary, secondary):
            if k and len(k) > 10 and k not in seen:
                self._api_keys.append(k)
                seen.add(k)
        self.api_key = self._api_keys[0] if self._api_keys else ""
        self.base_url = "https://openrouter.ai/api/v1"
        self.default_model = default_model or os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")

    def is_configured(self) -> bool:
        return bool(self._api_keys)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        if not self.is_configured():
            raise RuntimeError("OpenRouter API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        candidates = [
            model or self.default_model,
            "meta-llama/llama-3.3-70b-instruct",
            "deepseek/deepseek-chat",
            "mistralai/mistral-large-2407",
            "google/gemini-2.0-flash-exp:free",
        ]
        models_to_try: list[str] = []
        for c in candidates:
            if c and c not in models_to_try:
                models_to_try.append(c)

        last_error: Exception | None = None

        # Outer loop: rotate keys; inner loop: rotate models per key
        for api_key in self._api_keys:
            headers = {
                "Authorization": f"Bearer {api_key}",
                "HTTP-Referer": "https://hermes.ai",
                "X-Title": "Hermes AI Platform",
                "Content-Type": "application/json",
            }
            key_exhausted = False
            for m in models_to_try:
                try:
                    payload = {
                        "model": m,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    }
                    async with httpx.AsyncClient(timeout=60.0) as client:
                        resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                        if resp.status_code == 200:
                            raw = resp.json()["choices"][0]["message"].get("content", "").strip()
                            return strip_thinking_tokens(raw)
                        elif resp.status_code == 429:
                            logger.warning("OpenRouter rate limit on key[...%s] model %s, trying next", api_key[-6:], m)
                            continue
                        elif resp.status_code in (401, 403):
                            logger.warning("OpenRouter auth failed on key[...%s], rotating to next key", api_key[-6:])
                            key_exhausted = True
                            break
                        else:
                            logger.warning("OpenRouter key[...%s] model %s returned %s: %s", api_key[-6:], m, resp.status_code, resp.text[:100])
                except Exception as e:
                    logger.warning("OpenRouter key[...%s] model %s failed: %s", api_key[-6:], m, e)
                    last_error = e
            if key_exhausted:
                continue  # Try next key with all models

        raise RuntimeError(f"All OpenRouter keys and models failed. Last error: {last_error}")


class BytezProvider(BaseLLMProvider):
    """Bytez Cloud Provider."""

    provider_id = "bytez"
    name = "Bytez API"

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None):
        self.api_key = api_key or os.getenv("BYTEZ_API_KEY", "") or getattr(settings, "BYTEZ_API_KEY", "")
        self.default_model = default_model or os.getenv("BYTEZ_MODEL", "Qwen/Qwen2.5-7B-Instruct")

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        if not self.is_configured():
            raise RuntimeError("Bytez API key not configured")

        try:
            from bytez import Bytez
            client = Bytez(self.api_key)
            target_model = model or self.default_model
            m = client.model(target_model)
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            res = m.run(full_prompt, model_params={"max_new_tokens": max_tokens, "temperature": temperature})
            if hasattr(res, "output") and res.output:
                return strip_thinking_tokens(str(res.output))
            elif hasattr(res, "error") and res.error:
                raise RuntimeError(f"Bytez error: {res.error}")
        except Exception as e:
            logger.warning("Bytez inference failed: %s", e)
            raise RuntimeError(f"Bytez inference failed: {e}")
        return ""



def get_opencode_auth_key(service: str = "nvidia") -> str:
    """Read credentials auto-configured in ~/.local/share/opencode/auth.json."""
    try:
        from pathlib import Path
        import json
        auth_path = Path.home() / ".local" / "share" / "opencode" / "auth.json"
        if auth_path.exists():
            data = json.loads(auth_path.read_text(encoding="utf-8"))
            if service in data and "key" in data[service]:
                return data[service]["key"]
    except Exception:
        pass
    return ""


def is_opencode_cli_available() -> bool:
    """Return True if opencode CLI binary exists on the system."""
    import shutil
    from pathlib import Path
    return bool(shutil.which("opencode")) or (
        Path.home() / "AppData" / "Roaming" / "npm" / "opencode.ps1"
    ).exists()


class OpenCodeNvidiaProvider(BaseLLMProvider):
    """OpenCode CLI runner + NVIDIA NIM provider.

    Executes free high-context models directly via OpenCode CLI:
    - opencode/nemotron-3.5-lightning-free (262k context, reasoning)
    - opencode/nemotron-3-ultra-free (1M context, 128k output)
    - opencode/step-5-preview-free (1M context, code & AST)
    - opencode/mimo-v2.6-flash-free (200k context, fast QA)
    - opencode/muse-spark-1.3-contributor-free (1M context)

    Also cascades to NVIDIA NIM REST endpoint using credentials discovered from
    ~/.local/share/opencode/auth.json or hermes/.env.
    """

    provider_id = "opencode"
    name = "OpenCode Free Swarm"

    OPENCODE_FREE_MODELS = [
        "opencode/nemotron-3.5-lightning-free",
        "opencode/nemotron-3-ultra-free",
        "opencode/step-5-preview-free",
        "opencode/mimo-v2.6-flash-free",
        "opencode/muse-spark-1.3-contributor-free",
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
    ):
        self.api_key = (
            api_key
            or os.getenv("NVIDIA_API_KEY", "")
            or getattr(settings, "NVIDIA_API_KEY", "")
            or get_opencode_auth_key("nvidia")
        )
        self.base_url = (
            base_url
            or os.getenv("OPENCODE_BASE_URL", "")
            or getattr(settings, "OPENCODE_BASE_URL", "https://integrate.api.nvidia.com/v1")
        ).rstrip("/")
        self.default_model = (
            default_model
            or os.getenv("OPENCODE_MODEL", "")
            or getattr(settings, "OPENCODE_MODEL", "opencode/nemotron-3.5-lightning-free")
        )
        self.enabled = os.getenv("OPENCODE_ENABLED", "true").lower() in ("true", "1", "yes")

    def is_configured(self) -> bool:
        return bool(
            self.enabled
            and (is_opencode_cli_available() or (self.api_key and len(self.api_key) > 5))
        )

    async def _generate_via_cli(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: str = "opencode/nemotron-3.5-lightning-free",
        timeout_sec: float = 60.0,
    ) -> str:
        import asyncio
        import json
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        cmd = [
            "powershell", "-NoProfile", "-Command",
            f"echo '' | opencode run --format json -m {model} {json.dumps(full_prompt)}"
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
        except asyncio.TimeoutError:
            proc.kill()
            raise TimeoutError(f"OpenCode CLI execution timed out after {timeout_sec}s")

        out_lines = stdout.decode("utf-8", errors="replace").splitlines()
        chunks: list[str] = []
        for line in out_lines:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
                if ev.get("type") == "text":
                    txt = ev.get("part", {}).get("text", "")
                    if txt:
                        chunks.append(txt)
            except Exception:
                continue

        raw = "".join(chunks).strip()
        if not raw:
            raise RuntimeError(f"OpenCode CLI yielded no text response for model {model}")
        return strip_thinking_tokens(raw)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        if not self.is_configured():
            raise RuntimeError("OpenCode provider not configured (neither opencode CLI nor NVIDIA key found)")

        target_model = model or self.default_model

        # Priority 1: Execute via OpenCode CLI if model is an OpenCode free model or CLI is available
        if is_opencode_cli_available() and (target_model.startswith("opencode/") or not self.api_key):
            try:
                res = await self._generate_via_cli(prompt, system_prompt, model=target_model)
                logger.info("OpenCode CLI successfully generated via model=%s", target_model)
                return res
            except Exception as e:
                logger.warning("OpenCode CLI failed on %s: %s", target_model, e)
                if not self.api_key:
                    raise

        # Priority 2: Fallback to NVIDIA NIM HTTP API if api_key is configured
        if self.api_key and len(self.api_key) > 5:
            messages: list[dict] = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            candidates = [target_model, "nvidia/llama-3.1-nemotron-70b-instruct", "meta/llama-3.1-70b-instruct"]
            for m in candidates:
                if m.startswith("opencode/"):
                    continue
                try:
                    payload = {
                        "model": m,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": min(max_tokens, 4096),
                    }
                    async with httpx.AsyncClient(timeout=60.0) as client:
                        resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                    if resp.status_code == 200:
                        raw = resp.json()["choices"][0]["message"].get("content", "").strip()
                        return strip_thinking_tokens(raw)
                except Exception as exc:
                    logger.warning("NVIDIA NIM HTTP fallback failed for %s: %s", m, exc)

        raise RuntimeError("All OpenCode and NVIDIA inference attempts failed")


class GenericOpenAIProvider(BaseLLMProvider):
    """Generic OpenAI-Compatible API Provider."""

    provider_id = "openai_compatible"
    name = "OpenAI-Compatible Endpoint"

    def __init__(self, api_key: str, base_url: str, default_model: str = "default"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    def is_configured(self) -> bool:
        return bool(self.base_url)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            if resp.status_code == 200:
                raw = resp.json()["choices"][0]["message"].get("content", "").strip()
                return strip_thinking_tokens(raw)
            raise RuntimeError(f"OpenAI-compatible endpoint returned HTTP {resp.status_code}: {resp.text[:120]}")


# ---------------------------------------------------------------------------
# Provider Registry & Fallback Router
# ---------------------------------------------------------------------------

class LLMProviderRegistry:
    """Registry managing available LLM providers with multi-tier fallback."""

    def __init__(self):
        self._providers: dict[str, BaseLLMProvider] = {}
        self._init_defaults()

    def _init_defaults(self) -> None:
        self.register(OllamaProvider())
        self.register(GroqProvider())
        self.register(OpenRouterProvider())
        self.register(DeepSeekProvider())
        self.register(NvidiaProvider())
        self.register(BytezProvider())
        self.register(OpenCodeNvidiaProvider())  # OpenCode relay → NVIDIA NIM

    def register(self, provider: BaseLLMProvider) -> None:
        self._providers[provider.provider_id] = provider

    def get(self, provider_id: str) -> Optional[BaseLLMProvider]:
        return self._providers.get(provider_id)

    def list_available(self) -> list[str]:
        return [pid for pid, p in self._providers.items() if p.is_configured()]

    async def generate_with_fallback(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        preferred_provider: Optional[str] = None,
        preferred_model: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        """Execute generation across preferred provider, cascading to configured fallbacks."""
        # Build priority list
        ladder: list[BaseLLMProvider] = []
        if preferred_provider and preferred_provider in self._providers:
            ladder.append(self._providers[preferred_provider])

        # If this call is for a local dot targeting qwen3:4b or ollama:
        if preferred_provider == "ollama" or preferred_model == "qwen3:4b":
            # Primary is Ollama with qwen3:4b; if local ollama is down, fallback to groq
            if "ollama" in self._providers and self._providers["ollama"] not in ladder:
                ladder.append(self._providers["ollama"])
            if "groq" in self._providers and self._providers["groq"].is_configured() and self._providers["groq"] not in ladder:
                ladder.append(self._providers["groq"])
        else:
            # For cloud / high-reasoning dots, cascade across configured cloud & relay providers (do NOT leak to local qwen3:4b)
            for pid in ["groq", "openrouter", "opencode", "deepseek", "nvidia", "bytez"]:
                p = self._providers.get(pid)
                if p and p not in ladder and p.is_configured():
                    ladder.append(p)

        last_error = None
        for prov in ladder:
            try:
                # Use preferred_model if matching preferred provider or generally requested
                m = preferred_model if (not preferred_provider or preferred_provider == prov.provider_id) else None
                res = await prov.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    model=m,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                if res:
                    logger.info("Successfully generated via %s (model=%s)", prov.name, m or "default")
                    return res
            except Exception as exc:
                logger.warning("Provider %s failed: %s. Trying next...", prov.name, exc)
                last_error = exc

        logger.error("All configured LLM providers failed. Last error: %s", last_error)
        return ""


# Global singleton provider registry
llm_registry = LLMProviderRegistry()
