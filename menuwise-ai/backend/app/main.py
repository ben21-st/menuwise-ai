from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from app.config import settings
from app.database import db
from app.middleware.security import SecurityHeadersMiddleware, CorrelationIDMiddleware, MaintenanceMiddleware
from app.routes import auth, restaurants, menu, orders, payments, embed, analytics, settings as settings_routes

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="MenuWise AI API",
    description="Multi-Tenant AI-Powered Restaurant Management Platform",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(CorrelationIDMiddleware)
app.add_middleware(MaintenanceMiddleware)

# Include routers
app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(embed.router)
app.include_router(analytics.router)
app.include_router(settings_routes.router)

@app.on_event("startup")
async def startup():
    await db.connect()
    logger.info("🚀 MenuWise AI Platform started successfully")

@app.on_event("shutdown")
async def shutdown():
    await db.disconnect()
    logger.info("MenuWise AI Platform shut down")

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "2.0.0",
        "environment": settings.ENVIRONMENT,
        "maintenance": settings.MAINTENANCE_MODE
    }

@app.get("/")
async def root():
    return {
        "message": "Welcome to MenuWise AI Platform",
        "version": "2.0.0",
        "docs": "/docs"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )