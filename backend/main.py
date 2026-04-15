"""SOC AI Toolkit — FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from core.database import get_db
from core.database import init_db
from core.cache import close_redis
from core.middleware import setup_middleware
from core.auth import create_access_token
from ai.router import get_ai_router

# Module routers
from modules.triage.router import router as triage_router
from modules.ioc.router import router as ioc_router
from modules.rules.router import router as rules_router
from modules.mitre.router import router as mitre_router
from modules.logs.router import router as logs_router
from modules.reports.router import router as reports_router
from modules.playbooks.router import router as playbooks_router
from modules.severity.router import router as severity_router
from modules.settings.router import router as settings_router

# Logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting SOC AI Toolkit [%s]", settings.app_env)

    # Initialize database (dev: create tables automatically)
    if settings.debug:
        try:
            await init_db()
            logger.info("Database tables created (dev mode)")
        except Exception as e:
            logger.warning("Database init skipped: %s", e)

    # Check AI providers
    try:
        ai_router = get_ai_router()
        status_info = await ai_router.get_status()
        logger.info("AI Router status: %s", status_info)
    except Exception as e:
        logger.warning("AI status check skipped: %s", e)

    yield

    # Shutdown
    logger.info("Shutting down SOC AI Toolkit")
    try:
        ai_router = get_ai_router()
        await ai_router.close()
    except Exception:
        pass
    try:
        await close_redis()
    except Exception:
        pass


app = FastAPI(
    title="SOC AI Toolkit",
    description=(
        "Unified platform for SOC analysts — alert triage, IoC enrichment, "
        "detection rule generation, MITRE ATT&CK mapping, and report generation, "
        "powered by pluggable AI (local Ollama + cloud Anthropic)."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Middleware
setup_middleware(app)

# Register module routers under /api/v1
API_PREFIX = "/api/v1"
app.include_router(triage_router, prefix=API_PREFIX)
app.include_router(ioc_router, prefix=API_PREFIX)
app.include_router(rules_router, prefix=API_PREFIX)
app.include_router(mitre_router, prefix=API_PREFIX)
app.include_router(logs_router, prefix=API_PREFIX)
app.include_router(reports_router, prefix=API_PREFIX)
app.include_router(playbooks_router, prefix=API_PREFIX)
app.include_router(severity_router, prefix=API_PREFIX)
app.include_router(settings_router, prefix=API_PREFIX)


# --- Root & Health endpoints ---

@app.get("/", tags=["Health"])
async def root():
    return {
        "name": settings.app_name,
        "version": "0.1.0",
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    ai_router = get_ai_router()
    ai_status = await ai_router.get_status()
    return {
        "status": "healthy",
        "environment": settings.app_env,
        "ai": ai_status,
    }


@app.get("/api/v1/dashboard/metrics", tags=["Dashboard"])
async def dashboard_metrics(db: AsyncSession = Depends(get_db)):
    """Return aggregate metrics for the dashboard."""
    from sqlalchemy import func, select
    from modules.triage.models import Alert, TriageResult
    from modules.ioc.models import IoCLookup
    from modules.rules.models import DetectionRule

    try:
        alerts_count = (await db.execute(select(func.count(Alert.id)))).scalar() or 0
        triages_count = (await db.execute(select(func.count(TriageResult.id)))).scalar() or 0
        iocs_count = (await db.execute(select(func.count(IoCLookup.id)))).scalar() or 0
        rules_count = (await db.execute(select(func.count(DetectionRule.id)))).scalar() or 0

        # Feedback stats
        agree_count = (await db.execute(
            select(func.count(TriageResult.id)).where(TriageResult.analyst_feedback == "agree")
        )).scalar() or 0
        disagree_count = (await db.execute(
            select(func.count(TriageResult.id)).where(TriageResult.analyst_feedback == "disagree")
        )).scalar() or 0
    except Exception:
        # DB not available — return zeros
        alerts_count = triages_count = iocs_count = rules_count = 0
        agree_count = disagree_count = 0

    return {
        "alerts_submitted": alerts_count,
        "triages_completed": triages_count,
        "iocs_enriched": iocs_count,
        "rules_created": rules_count,
        "feedback": {
            "agree": agree_count,
            "disagree": disagree_count,
        },
    }


@app.post("/api/v1/auth/token", tags=["Auth"])
async def get_dev_token(username: str = "analyst", role: str = "analyst"):
    """
    Generate a JWT token (dev/demo endpoint).
    In production, this would be replaced with proper auth flow.
    """
    token = create_access_token(data={"sub": username, "role": role})
    return {"access_token": token, "token_type": "bearer"}
