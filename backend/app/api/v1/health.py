from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import settings

router = APIRouter(prefix="/health", tags=["Health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    application: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    status: Literal["ready"]


class LivenessResponse(BaseModel):
    status: Literal["alive"]


@router.get("", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Return general backend health information."""

    return HealthResponse(
        status="ok",
        application=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness_check() -> ReadinessResponse:
    """Indicate whether the application is ready to receive requests."""

    return ReadinessResponse(status="ready")


@router.get("/live", response_model=LivenessResponse)
async def liveness_check() -> LivenessResponse:
    """Indicate whether the application process is alive."""

    return LivenessResponse(status="alive")
