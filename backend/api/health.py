from fastapi import APIRouter, Depends
from datetime import datetime, timezone
from config import get_settings, Settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(settings: Settings = Depends(get_settings)):
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ready")
async def readiness_check():
    return {"status": "ready", "timestamp": datetime.now(timezone.utc).isoformat()}
