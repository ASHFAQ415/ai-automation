"""Main FastAPI application entry point — FALTU AI Automation Platform v2.0.
Lifespan orchestrates: DB init, Telegram bot, HealthMonitor, FollowUpAgent,
WhatsApp webhook, and all API routes.
"""
from __future__ import annotations
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.routers import (
    leads_router, approvals_router, projects_router,
    stats_router, graph_router, whatsapp_router, instagram_router, web_design_router, payments_router,
    observability_router, dots_router, tasks_router, intelligence_router,
)
from app.routers.faltu import router as faltu_router
from app.routers.agent_tools import router as agent_tools_router
from app.services.notifier import register_ws_client, unregister_ws_client
from app.services.telegram_bot import start_telegram_bot, stop_telegram_bot
from app.services.health_monitor import start_health_monitor, stop_health_monitor
from app.services.followup_agent import start_followup_agent, stop_followup_agent
from app.services.observability import setup_logging, ObservabilityMiddleware
from app.services.scheduler import start_scheduler, stop_scheduler

# H-5 Fix: Rate limiting via SlowAPI to prevent lead/webhook flooding
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address
    _SLOWAPI_AVAILABLE = True
except ImportError:
    _SLOWAPI_AVAILABLE = False
    logger_pre = logging.getLogger("server")
    logger_pre.warning("slowapi not installed — rate limiting DISABLED. Run: pip install slowapi")

setup_logging()
logger = logging.getLogger("server")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    logger.info("=" * 55)
    logger.info("  FALTU AI Automation Platform v%s — Starting Up", settings.APP_VERSION)
    logger.info("=" * 55)

    # 1. Initialize DB (create tables if not exist)
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized.")

    # 1b. Reconcile stale interrupted builds so double-build guard never deadlocks
    try:
        from datetime import datetime, timezone
        from sqlalchemy import update
        from app.database import AsyncSessionLocal
        from app.models import ProjectBuild

        async with AsyncSessionLocal() as db:
            res = await db.execute(
                update(ProjectBuild)
                .where(ProjectBuild.status.in_(["GENERATING_CODE", "BUILDING"]))
                .where(ProjectBuild.completed_at.is_(None))
                .values(status="INTERRUPTED", completed_at=datetime.now(timezone.utc))
            )
            await db.commit()
            if res.rowcount:
                logger.warning("Reconciled %d stale interrupted build(s) on startup.", res.rowcount)
    except Exception as exc:
        logger.warning("Stale build reconciliation skipped: %s", exc)

    # 2. Ensure projects output directory exists
    settings.PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("Projects output directory: %s", settings.PROJECTS_DIR)

    # 3. Start FALTU Telegram Bot (@Preetikaa_bot — Authorized: %s)
    if settings.TELEGRAM_BOT_TOKEN:
        start_telegram_bot()
        logger.info("FALTU Telegram Bot polling started — Authorized user: %s", settings.TELEGRAM_CHAT_ID)
    else:
        logger.warning("Telegram bot DISABLED — TELEGRAM_BOT_TOKEN not set in hermes/.env")

    # 4. Start SystemHealthMonitorAgent (every 5 min)
    start_health_monitor()
    logger.info("SystemHealthMonitorAgent started (interval: 5 min)")

    # 5. Start ClientFollowUpAgent (every 30 min)
    start_followup_agent()
    logger.info("ClientFollowUpAgent started (interval: 30 min)")

    # 6. Start Autonomous Scheduler (Weekly Lead Report, scheduled skills)
    start_scheduler()
    logger.info("Autonomous Automation Scheduler started.")

    # 6. Log FALTU engine configuration
    logger.info("Primary AI: Ollama %s at %s", settings.OLLAMA_MODEL, settings.OLLAMA_BASE_URL)
    logger.info("Fallback AI: Groq %s (%s)", settings.GROQ_MODEL, "ENABLED" if settings.GROQ_API_KEY else "DISABLED")
    logger.info("Discord: %s | WhatsApp: %s | Email: %s",
                "ENABLED" if settings.DISCORD_BOT_TOKEN else "DISABLED",
                "ENABLED" if settings.WHATSAPP_ENABLED else "DISABLED",
                "ENABLED" if settings.EMAIL_ADDRESS else "DISABLED")

    # ── L-1: Startup Credential Audit ────────────────────────────────────────
    warn_count = 0
    if not settings.TELEGRAM_BOT_TOKEN:
        logger.warning("[CRED-AUDIT] TELEGRAM_BOT_TOKEN not set — Telegram bot DISABLED")
        warn_count += 1
    if not settings.GROQ_API_KEY:
        logger.warning("[CRED-AUDIT] GROQ_API_KEY not set — Groq Cloud fallback DISABLED")
        warn_count += 1
    if settings.API_SECRET_KEY == "hermes-dev-key-change-me":
        logger.warning(
            "[CRED-AUDIT] API_SECRET_KEY is the default dev value! "
            "Set a strong secret in hermes/.env (API_SECRET_KEY=...) before exposing to network."
        )
        warn_count += 1
    if warn_count == 0:
        logger.info("[CRED-AUDIT] ✅ All critical credentials present")

    logger.info("=" * 55)
    logger.info("  ✅ FALTU Platform ready: http://%s:%s", settings.HOST, settings.PORT)
    logger.info("  📖 API Docs: http://%s:%s/docs", settings.HOST, settings.PORT)
    logger.info("=" * 55)

    yield  # ← Application runs here

    # ── Shutdown ──────────────────────────────────────────────────────────────
    logger.info("Shutting down Hermes Platform...")
    if settings.TELEGRAM_BOT_TOKEN:
        await stop_telegram_bot()
    await stop_health_monitor()
    await stop_followup_agent()
    stop_scheduler()
    logger.info("Hermes Platform shutdown complete.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "FALTU: Autonomous AI Lead-to-Sales & Project Builder Platform — "
        "Powered by Qwen3:4b on RTX 3050 with Groq Cloud fallback"
    ),
    lifespan=lifespan,
)

# CORS — C-2 Fix: wildcard + credentials is a spec violation; use explicit origin list
_cors_origins_raw = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000,http://localhost:8080")
CORS_ORIGINS = [o.strip() for o in _cors_origins_raw.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Telemetry & Request Observability (Phase 8)
app.add_middleware(ObservabilityMiddleware)

# H-5 Fix: Attach rate limiter to app state
if _SLOWAPI_AVAILABLE:
    limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    logger.info("[RATE-LIMIT] SlowAPI active: 200 req/min default per IP")

# ── API Routers ───────────────────────────────────────────────────────────────
app.include_router(leads_router)
app.include_router(approvals_router)
app.include_router(projects_router)
app.include_router(stats_router)
app.include_router(graph_router)
app.include_router(dots_router)
app.include_router(tasks_router)
app.include_router(intelligence_router)
app.include_router(whatsapp_router)
app.include_router(instagram_router)
app.include_router(web_design_router)
app.include_router(payments_router)
app.include_router(observability_router)
app.include_router(faltu_router)
app.include_router(agent_tools_router)


# ── WebSocket: Live Dashboard Notifications ───────────────────────────────────
@app.websocket("/ws/notifications")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    register_ws_client(websocket)
    try:
        while True:
            await websocket.receive_text()   # keep alive
    except WebSocketDisconnect:
        unregister_ws_client(websocket)
    except Exception:
        unregister_ws_client(websocket)


# ── Health Probes: Liveness & Readiness (Phase 7 / Section 14A.5) ─────────────
@app.get("/api/health", tags=["System"])
async def health_check():
    """General health check returning operational summary."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "ollama_model": settings.OLLAMA_MODEL,
        "groq_enabled": bool(settings.GROQ_API_KEY),
        "telegram_enabled": bool(settings.TELEGRAM_BOT_TOKEN),
        "discord_enabled": bool(settings.DISCORD_BOT_TOKEN),
        "whatsapp_enabled": settings.WHATSAPP_ENABLED,
    }


@app.get("/api/auth/token", tags=["System"], include_in_schema=False)
async def retired_client_auth_token():
    """Do not disclose the administrator API key to loopback/browser callers."""
    from fastapi import HTTPException

    raise HTTPException(status_code=410, detail="Automatic API-key disclosure is disabled. Enter the key in the local dashboard.")


@app.get("/api/health/live", tags=["System"])
async def liveness_probe():
    """Liveness probe: verifies process is alive (PROCESS_RUNNING)."""
    return {"status": "PROCESS_RUNNING", "version": settings.APP_VERSION}


@app.get("/api/health/ready", tags=["System"])
async def readiness_probe():
    """Readiness probe: verifies APPLICATION_HEALTHY (Database, WAL, Disk, Services)."""
    from fastapi.responses import JSONResponse
    from sqlalchemy import text
    from app.database import engine

    checks = {
        "database": False,
        "wal_mode": False,
        "projects_storage": False,
    }

    # 1. Check Database connection & WAL mode
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            checks["database"] = True

            wal_res = await conn.execute(text("PRAGMA journal_mode"))
            mode = wal_res.scalar()
            checks["wal_mode"] = str(mode).upper() == "WAL"
    except Exception as e:
        logger.error("Readiness check database error: %s", e)

    # 2. Check Projects storage writeability
    try:
        test_file = settings.PROJECTS_DIR / ".ready_check"
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink(missing_ok=True)
        checks["projects_storage"] = True
    except Exception as e:
        logger.error("Readiness check storage error: %s", e)

    is_healthy = checks["database"] and checks["projects_storage"]
    status_code = 200 if is_healthy else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "APPLICATION_HEALTHY" if is_healthy else "APPLICATION_DEGRADED",
            "checks": checks,
            "version": settings.APP_VERSION,
        }
    )


@app.get("/docs/operator-guide.pdf", tags=["Documentation"])
async def download_operator_guide():
    """Download the current Hermes operator guide PDF."""
    from fastapi.responses import FileResponse

    guide_path = Path(__file__).resolve().parent.parent / "docs" / "HERMES_OPERATOR_GUIDE.pdf"
    if not guide_path.is_file():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Operator guide PDF has not been generated")
    return FileResponse(
        path=guide_path,
        media_type="application/pdf",
        filename="HERMES_OPERATOR_GUIDE.pdf",
        content_disposition_type="attachment",
    )


# ── Static Frontend (React dist/ with SPA fallback) ──────────────────────────
DIST_DIR = Path(__file__).resolve().parent.parent / "dist"
LEGACY_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
STATIC_DIR = DIST_DIR if DIST_DIR.exists() else LEGACY_FRONTEND_DIR
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    @app.exception_handler(404)
    async def spa_fallback(request, exc):
        from fastapi.responses import FileResponse, JSONResponse
        if request.url.path.startswith("/api") or request.url.path.startswith("/ws"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        index_file = STATIC_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return JSONResponse({"detail": "Frontend not built"}, status_code=404)
