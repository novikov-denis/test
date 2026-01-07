from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from loguru import logger
import sys
import os

from app.config import settings
from app.database import init_db, close_db, async_session
from app.bot import start_bot, stop_bot
from app.services import AuthService
from app.routers import (
    auth_router,
    users_router,
    groups_router,
    notification_rules_router,
    tracker_requests_router,
    webhook_router,
)


# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG" if settings.debug else "INFO",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting application...")
    
    # Initialize database
    await init_db()
    logger.info("Database initialized")
    
    # Create default admin
    async with async_session() as db:
        auth_service = AuthService(db)
        admin = await auth_service.create_default_admin()
        if admin:
            logger.info(f"Default admin created: {admin.username}")
        await db.commit()
    
    # Start bot
    await start_bot()
    
    logger.info("Application started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    await stop_bot()
    await close_db()
    logger.info("Application stopped")


# Create FastAPI application
app = FastAPI(
    title="Yandex Tracker Notification Bot",
    description="Bot for sending notifications from Yandex Tracker to Telegram",
    version="1.0.0",
    lifespan=lifespan,
)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API routers
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(groups_router, prefix="/api")
app.include_router(notification_rules_router, prefix="/api")
app.include_router(tracker_requests_router, prefix="/api")
app.include_router(webhook_router, prefix="/api")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# API info endpoint
@app.get("/api")
async def api_info():
    """API information endpoint."""
    return {
        "name": "Yandex Tracker Notification Bot API",
        "version": "1.0.0",
        "docs": "/docs",
        "webhook_url": "/api/webhook/yandex-tracker",
    }


# Serve static files for admin UI
admin_ui_path = os.path.join(os.path.dirname(__file__), "..", "admin-ui", "dist")
if os.path.exists(admin_ui_path):
    app.mount("/assets", StaticFiles(directory=os.path.join(admin_ui_path, "assets")), name="assets")
    
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """Serve SPA for all other routes."""
        # Don't serve SPA for API routes
        if full_path.startswith("api/"):
            return {"error": "Not found"}
        
        index_path = os.path.join(admin_ui_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"error": "Admin UI not built"}


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
