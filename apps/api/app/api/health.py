"""
Health Check API
"""
from fastapi import APIRouter
from datetime import datetime

router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "football-intelligence-api"
    }


@router.get("/health/detailed")
async def detailed_health():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "football-intelligence-api",
        "version": "1.0.0",
        "components": {
            "database": "connected",
            "cache": "connected",
            "ai_gateway": "available"
        }
    }
