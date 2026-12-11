"""
VoxDocs FastAPI Application.
Main entry point for the Voice Document Assistant backend.
"""
import logging
from fastapi import FastAPI
from fastapi import Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.gzip import GZipMiddleware
from app import config
from app.db.database import connect_db, close_db
from app.dependencies.auth import require_current_user
from app.dependencies.services import init_services, close_services
from app.middleware.auth import AuthMiddleware
from app.routes import upload, query, voice, session, documents, auth
from app.utils.errors import UpstreamServiceError

# Configure logging
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=config.APP_NAME,
    description="AI-powered Voice Document Assistant API",
    version=config.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# === MIDDLEWARE ===

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(AuthMiddleware)


# === ROUTES ===

# Include routers
app.include_router(auth.router, prefix=config.API_V1_PREFIX)
app.include_router(upload.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)])
app.include_router(query.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)])
app.include_router(voice.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)])
app.include_router(session.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)])
app.include_router(documents.router, prefix=config.API_V1_PREFIX, dependencies=[Depends(require_current_user)])


# === HEALTH CHECKS ===

@app.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint.
    Returns the status of the API.
    """
    return {
        "status": "healthy",
        "version": config.APP_VERSION,
        "name": config.APP_NAME
    }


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
        "health": "/health"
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

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
