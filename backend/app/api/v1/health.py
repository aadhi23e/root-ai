from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.schemas.health import (
    HealthResponse,
    InferenceHealthResponse,
    LivenessResponse,
    ReadinessResponse,
)
from app.services.inference_client import (
    InferenceProviderError,
    get_inference_client,
)

router = APIRouter(prefix="/health", tags=["Health"])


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


@router.get(
    "/inference",
    response_model=InferenceHealthResponse,
)
async def inference_health_check() -> InferenceHealthResponse:
    """Check inference provider connectivity and configured model availability."""

    client = get_inference_client()

    try:
        available_models = await client.check_connection()
    except InferenceProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Inference provider is unavailable.",
        ) from exc

    if settings.inference_model not in available_models:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configured inference model is not available.",
        )

    return InferenceHealthResponse(
        status="available",
        configured_model=settings.inference_model,
        available_models=available_models,
    )
