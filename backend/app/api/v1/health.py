from typing import Literal

from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.inference.errors import ProviderError
from app.inference.registry import provider_registry
from app.schemas.health import (
    HealthResponse,
    InferenceHealthResponse,
    LivenessResponse,
    ProviderHealthItem,
    ReadinessResponse,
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
    """Check connectivity and model availability for registered providers."""

    provider_results: list[ProviderHealthItem] = []

    for adapter_key in provider_registry.keys():
        adapter = provider_registry.get(adapter_key)

        try:
            models = await adapter.list_models()

            provider_results.append(
                ProviderHealthItem(
                    provider=adapter_key,
                    healthy=True,
                    model_count=len(models),
                    available_models=[
                        model.identifier for model in models
                    ],
                )
            )

        except ProviderError as exc:
            provider_results.append(
                ProviderHealthItem(
                    provider=adapter_key,
                    healthy=False,
                    error=exc.code,
                )
            )

    healthy_count = sum(
        1 for provider in provider_results if provider.healthy
    )

    result_status: Literal["available", "degraded", "unavailable"]

    if healthy_count == len(provider_results) and provider_results:
        result_status = "available"
    elif healthy_count > 0:
        result_status = "degraded"
    else:
        result_status = "unavailable"

    response = InferenceHealthResponse(
        status=result_status,
        providers=provider_results,
    )

    if result_status == "unavailable":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=response.model_dump(),
        )

    return response
