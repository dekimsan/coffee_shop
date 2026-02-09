"""
FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as v1_router
from app.config import settings

app = FastAPI(
    title="Coffee Shop API",
    description=(
        "Production-ready API for Coffee Shop user management. "
        "Includes registration, JWT authentication, email verification, "
        "role-based access control, and automatic cleanup of unverified users."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routers
app.include_router(v1_router)


@app.get(
    "/health",
    tags=["System"],
    summary="Health check",
    description="Returns application health status.",
)
async def health_check():
    return {"status": "ok", "environment": settings.APP_ENV}
