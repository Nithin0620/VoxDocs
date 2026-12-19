"""
VoxDocs FastAPI Application.
Main entry point for the Voice Document Assistant backend.
"""
import asyncio
import logging

from fastapi import FastAPI
from fastapi import Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.middleware.gzip import GZipMiddleware
from app import config
from app.db import database
from app.db.database import connect_db, close_db
from app.dependencies.auth import require_current_user
from app.dependencies.services import init_services, close_services
from app.middleware.auth import AuthMiddleware
from app.middleware.metrics import MetricsMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security import (
    CSRFMiddleware,
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
)
from app.routes import upload, query, voice, session, documents, auth
from app.utils.errors import UpstreamServiceError
from app.utils.metrics import CONTENT_TYPE_LATEST, render_prometheus


# Configure logging


class _HealthAccessFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if not isinstance(args, tuple) or len(args) < 3:
            return True
        path = str(args[2])
        return not (path.startswith("/health") or path.startswith("/ready"))


class _RequestContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            from app.utils.logging_context import request_id_ctx

            record.request_id = request_id_ctx.get()
        return True


def _configure_logging() -> None:
    from app import config
    from app.utils.logging_context import JSONFormatter, RequestIDFilter

    root = logging.getLogger()
    handlers = root.handlers or [logging.StreamHandler()]
    if not root.handlers:
        root.addHandler(handlers[0])
    for handler in handlers:
        formatter = (
            JSONFormatter()
            if config.LOG_FORMAT.lower() == "json"
            else logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - [%(request_id)s] %(message)s"
            )
        )
        handler.setFormatter(formatter)
        handler.addFilter(RequestIDFilter())
        handler.addFilter(_RequestContextFilter())

    root.setLevel(getattr(logging, config.LOG_LEVEL.upper(), logging.INFO))
    logging.getLogger("uvicorn.access").addFilter(_HealthAccessFilter())


def _configure_sentry() -> None:
    if not config.SENTRY_DSN:
        return
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
    except ImportError:
        logger.warning("SENTRY_DSN is set but sentry-sdk is not installed; error tracking disabled")
        return
    sentry_sdk.init(
        dsn=config.SENTRY_DSN,
        environment=config.SENTRY_ENVIRONMENT or config.APP_ENV,
        release=config.SENTRY_RELEASE or None,
        traces_sample_rate=config.SENTRY_TRACES_SAMPLE_RATE,
        integrations=[FastApiIntegration(), StarletteIntegration()],
    )


_configure_logging()
logger = logging.getLogger(__name__)
_configure_sentry()

# Create FastAPI app
app = FastAPI(
    title=config.APP_NAME,
    description="AI-powered Voice Document Assistant API",
    version=config.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# === MIDDLEWARE ===
# Starlette applies middleware in reverse registration order (last added is
# outermost). Order below is tuned so CORS wraps every response, auth runs
# before rate limiting/CSRF, and security headers cover auth failures too.

# Gzip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(CSRFMiddleware)
app.add_middleware(AuthMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(MetricsMiddleware)

# CORS must be outermost so browsers can read error responses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "Retry-After"],
)


# === ROUTES ===

# Include routers
app.include_router(auth.router, prefix=config.API_V1_PREFIX)
app.include_router(
    upload.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)]
)
app.include_router(
    query.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)]
)
app.include_router(
    voice.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)]
)
app.include_router(
    session.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)]
)
app.include_router(
    documents.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)]
)


# === HEALTH CHECKS ===


@app.get("/health")
async def health_check() -> dict:
    """
    Lightweight liveness probe.

    Returns process liveness only; use /ready for dependency checks.
    """
    return {
        "status": "healthy",
        "version": config.APP_VERSION,
        "name": config.APP_NAME,
    }


@app.get("/ready")
async def readiness_check() -> JSONResponse:
    """
    Readiness check used by orchestrators before routing traffic.

    Verifies MongoDB connectivity and vector-store access. Returns 503 when a
    dependency is unavailable so deployments do not send traffic to a
    half-initialized instance.
    """
    checks = {"database": False, "vector_store": False}

    if database.client is not None:
        try:
            await asyncio.wait_for(database.client.admin.command("ping"), timeout=2)
            checks["database"] = True
        except Exception as exc:
            logger.warning("Readiness database check failed: %s", exc)

    rag_service = getattr(app.state, "rag_service", None)
    if rag_service is not None:
        try:
            await asyncio.wait_for(rag_service.vector_store.get_stats(), timeout=2)
            checks["vector_store"] = True
        except Exception as exc:
            logger.warning("Readiness vector-store check failed: %s", exc)

    ready = all(checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "ready" if ready else "not_ready", "checks": checks},
    )


@app.get("/metrics")
async def metrics_endpoint() -> PlainTextResponse:
    return PlainTextResponse(render_prometheus(), media_type=CONTENT_TYPE_LATEST)


@app.get("/")
async def root() -> dict:
    """
    Root endpoint with API information.
    """
    return {
        "name": config.APP_NAME,
        "version": config.APP_VERSION,
        "description": "AI-powered Voice Document Assistant",
        "docs": "/docs",
        "health": "/health",
    }


# === ERROR HANDLERS ===


@app.exception_handler(UpstreamServiceError)
async def upstream_exception_handler(request, exc: UpstreamServiceError):
    """Map third-party failures to clean 502/503 responses."""
    logger.error("Upstream service failure (%s): %s", exc.service, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.service, "detail": exc.message},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """
    General exception handler for unhandled errors.
    """
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"},
    )


# === STARTUP/SHUTDOWN ===


@app.on_event("startup")
async def startup_event():
    """Called when application starts."""
    logger.info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
    logger.info("API documentation available at /docs")

    # Initialize MongoDB connection
    try:
        await connect_db()
        logger.info("✓ MongoDB Atlas connected")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {str(e)}")
        # Fail fast in production (STRICT_STARTUP=true). In development we allow
        # the app to boot so the API docs remain reachable while fixing config.
        if config.STRICT_STARTUP:
            logger.error("STRICT_STARTUP is enabled; aborting startup.")
            raise

    # Initialize app-scoped services (embedding/LLM clients, vector store).
    await init_services(app)


@app.on_event("shutdown")
async def shutdown_event():
    """Called when application shuts down."""
    logger.info(f"Shutting down {config.APP_NAME}")

    await close_services(app)

    # Close MongoDB connection
    try:
        await close_db()
        logger.info("✓ MongoDB connection closed")
    except Exception as e:
        logger.error(f"Error closing MongoDB: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
