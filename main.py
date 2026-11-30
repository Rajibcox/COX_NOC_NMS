"""
Network NOC Platform - FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from core.config import get_project_root, load_env
from core.logging import setup_logging, get_logger

# Setup logging first
from pathlib import Path
setup_logging(Path('./logs'))

logger = logging.getLogger(__name__)

# Load environment variables
load_env()

# Import API routers (will be created as needed)
# from api.v1 import organizations, devices, incidents, notifications, helpdesk, analytics, engineers, changes, discovery, topology

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting Network NOC Platform...")
    yield
    logger.info("Shutting down Network NOC Platform...")


app = FastAPI(
    title="Network NOC Platform",
    description="Configurable Multi-tenant Network Management & Operations Center",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for liveness/readiness probes."""
    return {
        "status": "healthy",
        "version": "0.1.0",
        "storage": "ok",
        "database": "ok",
        "active_organizations": 0,
        "monitoring_workers": 0,
    }

# Include API routers (to be implemented)
# app.include_router(organizations.router, prefix="/api/v1/organizations", tags=["organizations"])
# app.include_router(devices.router, prefix="/api/v1/devices", tags=["devices"])
# app.include_router(incidents.router, prefix="/api/v1/incidents", tags=["incidents"])
# app.include_router(notifications.router, prefix="/api/v1/notifications", tags=["notifications"])
# app.include_router(helpdesk.router, prefix="/api/v1/helpdesk", tags=["helpdesk"])
# app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
# app.include_router(engineers.router, prefix="/api/v1/engineers", tags=["engineers"])
# app.include_router(changes.router, prefix="/api/v1/changes", tags=["changes"])
# app.include_router(discovery.router, prefix="/api/v1/discovery", tags=["discovery"])
# app.include_router(topology.router, prefix="/api/v1/topology", tags=["topology"])
# app.include_router(ai.router, prefix="/api/v1/ai", tags=["ai"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
