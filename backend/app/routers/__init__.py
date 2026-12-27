"""Routers package — includes all API routes and WhatsApp webhook."""
from app.routers.approvals import router as approvals_router
from app.routers.dots import router as dots_router
from app.routers.graph import router as graph_router
from app.routers.leads import router as leads_router
from app.routers.observability import router as observability_router
from app.routers.payments import router as payments_router
from app.routers.projects import router as projects_router
from app.routers.stats import router as stats_router
from app.routers.whatsapp import router as whatsapp_router
from app.routers.instagram import router as instagram_router
from app.routers.web_design import router as web_design_router
from app.routers.tasks import router as tasks_router
from app.routers.intelligence import router as intelligence_router

__all__ = [
    "approvals_router",
    "dots_router",
    "graph_router",
    "instagram_router",
    "intelligence_router",
    "leads_router",
    "observability_router",
    "payments_router",
    "projects_router",
    "stats_router",
    "tasks_router",
    "web_design_router",
    "whatsapp_router",
]




