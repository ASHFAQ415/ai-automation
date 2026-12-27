"""Configuration module for AI Automation Platform.
All credentials are loaded exclusively from hermes/.env or backend/.env.
Never hardcode secrets here — use environment variables only.
"""
from __future__ import annotations

import os
import warnings
from pathlib import Path

from dotenv import load_dotenv
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# ── Credential loading order ─────────────────────────────────────────────────
# 1. hermes/.env  ← shared secrets (Telegram, Discord, Groq, Email, WhatsApp)
# 2. backend/.env ← local overrides
BASE_DIR = Path(__file__).resolve().parent.parent.parent
HERMES_ENV = BASE_DIR / "hermes" / ".env"
if HERMES_ENV.exists():
    load_dotenv(HERMES_ENV)

LOCAL_ENV = BASE_DIR / "backend" / ".env"
if LOCAL_ENV.exists():
    load_dotenv(LOCAL_ENV, override=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=True, extra="allow")

    # ── App ──────────────────────────────────────────────────────────────────
    APP_NAME: str = "FALTU AI Lead Automation & Project Builder"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False          # ← was True; exposes tracebacks in prod
    TEST_MODE: bool = (
        os.getenv("TEST_MODE", "false").lower() in ("true", "1", "yes")
        or "PYTEST_CURRENT_TEST" in os.environ
        or "pytest" in os.getenv("PYTEST_VERSION", "")
    )
    PORT: int = 8000
    HOST: str = "127.0.0.1"

    # ── API Security ─────────────────────────────────────────────────────────
    # Set API_SECRET_KEY in hermes/.env or backend/.env
    API_SECRET_KEY: str = os.getenv("API_SECRET_KEY", "hermes-dev-key-change-me")
    # Dedicated credential for Hermes typed, read-only FALTU API tools.
    # Never configure this as a general terminal/browser environment variable.
    FALTU_AGENT_API_KEY: str = os.getenv("FALTU_AGENT_API_KEY", "")
    APPROVAL_SIGNING_KEY: str = os.getenv("APPROVAL_SIGNING_KEY", "")
    DOTS_EXECUTION_ENABLED: bool = os.getenv("DOTS_EXECUTION_ENABLED", "false").lower() in ("true", "1", "yes")
    DOTS_RATE_LIMIT_PER_MINUTE: int = int(os.getenv("DOTS_RATE_LIMIT_PER_MINUTE", "20"))

    @field_validator("DEBUG", mode="before")
    @classmethod
    def normalise_debug_flag(cls, value: object) -> object:
        """Accept common deployment labels without accidentally enabling debug mode."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "production", "prod", "false", "0", "no", "off"}:
                return False
            if normalized in {"development", "dev", "true", "1", "yes", "on"}:
                return True
        return value

    @field_validator("API_SECRET_KEY", mode="after")
    @classmethod
    def warn_default_api_key(cls, v: str) -> str:
        """H-4 Fix: Warn loudly if the default dev key is in production use."""
        if v == "hermes-dev-key-change-me":
            warnings.warn(
                "\n" + "!" * 60 + "\n"
                "[SECURITY] API_SECRET_KEY is the default dev value.\n"
                "Set a strong secret in hermes/.env: API_SECRET_KEY=<random>\n"
                "!" * 60,
                stacklevel=2,
            )
        return v

    # ── Database ─────────────────────────────────────────────────────────────
    DATABASE_PATH: Path = BASE_DIR / "backend" / "ai_automation.db"
    # H-3 Fix: DATABASE_URL is computed from DATABASE_PATH via model_validator
    # so that overriding DATABASE_PATH in .env is correctly reflected.
    DATABASE_URL: str = ""

    @model_validator(mode="after")
    def compute_database_url(self) -> "Settings":
        """H-3 Fix: Derive DATABASE_URL from DATABASE_PATH so env overrides propagate."""
        if not self.DATABASE_URL:
            self.DATABASE_URL = f"sqlite+aiosqlite:///{self.DATABASE_PATH.as_posix()}"
        return self

    # ── Local Ollama LLM ─────────────────────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3:4b"
    OLLAMA_FALLBACK_MODEL: str = "qwen2.5:3b"

    @field_validator("OLLAMA_BASE_URL", mode="before")
    @classmethod
    def clean_ollama_base_url(cls, v: str) -> str:
        if isinstance(v, str):
            return v.replace("/v1", "").rstrip("/")
        return "http://localhost:11434"

    # ── Local llama.cpp Alternative Engine ───────────────────────────────────
    LLAMA_CPP_BASE_URL: str = os.getenv("LLAMA_CPP_BASE_URL", "http://localhost:8001/v1")
    LLAMA_CPP_MODEL: str = os.getenv("LLAMA_CPP_MODEL", "qwen3-4b-instruct-q4_k_m.gguf")
    LLAMA_CPP_ENABLED: bool = os.getenv("LLAMA_CPP_ENABLED", "false").lower() in ("true", "1", "yes")

    # ── Groq Cloud API ───────────────────────────────────────────────────────
    # Loaded from GROQ_API_KEY in hermes/.env
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # ── NVIDIA NIM API (via OpenCode relay) ─────────────────────────────────
    # Set NVIDIA_API_KEY in hermes/.env or backend/.env
    # Get free credits at https://build.nvidia.com/
    NVIDIA_API_KEY: str = os.getenv("NVIDIA_API_KEY", "")
    NVIDIA_MODEL: str = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-70b-instruct")

    # ── OpenRouter Cloud API ────────────────────────────────────────────────
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_API_KEY_2: str = os.getenv("OPENROUTER_API_KEY_2", "")  # Secondary/fallback key
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")

    # ── Bytez API ───────────────────────────────────────────────────────────
    BYTEZ_API_KEY: str = os.getenv("BYTEZ_API_KEY", "")
    BYTEZ_MODEL: str = os.getenv("BYTEZ_MODEL", "meta-llama/Meta-Llama-3.1-8B-Instruct")

    # ── Growth, SEO & Analytics ─────────────────────────────────────────────
    GA4_MEASUREMENT_ID: str = os.getenv("GA4_MEASUREMENT_ID", "")
    GOOGLE_SITE_VERIFICATION: str = os.getenv("GOOGLE_SITE_VERIFICATION", "")

    # ── OpenCode Relay (opencode.ai → NVIDIA backend) ────────────────────────
    # OpenCode is installed at: npm global → opencode (v1.18.29)
    # It exposes an OpenAI-compatible /v1 endpoint on localhost when running.
    OPENCODE_BASE_URL: str = os.getenv("OPENCODE_BASE_URL", "https://api.openai.com/v1")
    OPENCODE_NVIDIA_MODEL: str = os.getenv("OPENCODE_NVIDIA_MODEL", "meta/llama-3.1-70b-instruct")
    OPENCODE_ENABLED: bool = os.getenv("OPENCODE_ENABLED", "true").lower() in ("true", "1", "yes")

    # ── Telegram (Hermes @Preetikaa_bot) ─────────────────────────────────────
    # Loaded from hermes/.env: TELEGRAM_BOT_TOKEN, TELEGRAM_HOME_CHANNEL
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""    # maps from TELEGRAM_HOME_CHANNEL

    @field_validator("TELEGRAM_CHAT_ID", mode="before")
    @classmethod
    def resolve_telegram_chat_id(cls, v: str) -> str:
        # Support both TELEGRAM_CHAT_ID and TELEGRAM_HOME_CHANNEL env var names
        return v or os.getenv("TELEGRAM_HOME_CHANNEL", "") or os.getenv("TELEGRAM_ALLOWED_USERS", "")

    # ── Discord ──────────────────────────────────────────────────────────────
    DISCORD_BOT_TOKEN: str = ""
    DISCORD_GUILD_ID: str = ""
    DISCORD_CHANNEL_ID: str = os.getenv("DISCORD_CHANNEL_ID", "1442350843130282106")

    # ── WhatsApp (Cloud API & Bridge) ─────────────────────────────────────────
    WHATSAPP_ENABLED: bool = True
    WHATSAPP_ALLOWED_USERS: str = ""   # loaded from hermes/.env
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_APP_SECRET: str = ""
    # H-2 Fix: Shared secret between Hermes and the Baileys bridge process
    WHATSAPP_BRIDGE_SECRET: str = os.getenv("WHATSAPP_BRIDGE_SECRET", "")

    # ── Instagram (Meta Graph API & Webhooks) ─────────────────────────────────
    INSTAGRAM_ENABLED: bool = True
    INSTAGRAM_ACCOUNT_ID: str = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
    INSTAGRAM_ACCESS_TOKEN: str = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
    INSTAGRAM_APP_SECRET: str = os.getenv("INSTAGRAM_APP_SECRET", "")
    INSTAGRAM_VERIFY_TOKEN: str = os.getenv("INSTAGRAM_VERIFY_TOKEN", "faltu_ig_verify_token")
    INSTAGRAM_ALLOWED_USERS: str = os.getenv("INSTAGRAM_ALLOWED_USERS", "")


    # ── Razorpay Payment Gateway ─────────────────────────────────────────────
    # WIRING FIX: RAZORPAY_KEY_SECRET was referenced in payment_service.py
    # (generate_checkout_link, verify_razorpay_signature) but was never declared
    # in Settings — getattr() silently returned "" but raised AttributeError
    # in strict contexts. Now formally declared.
    RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "")
    RAZORPAY_WEBHOOK_SECRET: str = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")

    # ── YouPI PG V2 Payment Gateway ───────────────────────────────────────────
    PAYMENT_PROVIDER: str = os.getenv("PAYMENT_PROVIDER", "RAZORPAY").upper()
    YOUPI_BASE_URL: str = os.getenv("YOUPI_BASE_URL", "http://localhost:6100").rstrip("/")
    YOUPI_MERCHANT_ID: str = os.getenv("YOUPI_MERCHANT_ID", "")
    YOUPI_WEBHOOK_SECRET: str = os.getenv("YOUPI_WEBHOOK_SECRET", "")

    # ── Email (Gmail SMTP) ───────────────────────────────────────────────────
    EMAIL_ADDRESS: str = ""            # loaded from hermes/.env
    EMAIL_PASSWORD: str = ""           # loaded from hermes/.env
    EMAIL_SMTP_HOST: str = "smtp.gmail.com"
    EMAIL_SMTP_PORT: int = 587

    # ── Directories ──────────────────────────────────────────────────────────
    PROJECTS_DIR: Path = BASE_DIR / "projects"
    HERMES_DIR: Path = BASE_DIR / "hermes"
    BLENDER_PATH: Path = Path(os.getenv("BLENDER_PATH", r"D:\New folder (3)\blender\blender.exe"))
    XTTS_MODEL_DIR: Path = Path(os.getenv("XTTS_MODEL_DIR", r"D:\New folder (3)\anime\models\tts\tts_models--multilingual--multi-dataset--xtts_v2"))


    # ── Observability & Monitoring ───────────────────────────────────────────
    SENTRY_DSN: str = os.getenv("SENTRY_DSN", "")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

settings = Settings()


def under_pytest() -> bool:
    """Return True if running under pytest execution."""
    return "PYTEST_CURRENT_TEST" in os.environ


def bypass_allowed() -> bool:
    """Class B safety bypasses are only permitted when TEST_MODE is True AND running under pytest."""
    return bool(getattr(settings, "TEST_MODE", False) and under_pytest())

# PROJECTS_DIR is created lazily at first use, not at import time
