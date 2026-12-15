from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.authentication import CurrentUser
from app.inference.errors import ProviderError
from app.inference.registry import provider_registry
from app.schemas.model import ModelListResponse, ModelResponse
from app.schemas.provider import (
    ProviderHealthResponse,
    ProviderListResponse,
    ProviderModelSyncResponse,
    ProviderResponse,
)
from app.services import model_service, provider_service

router = APIRouter(
    prefix="/providers",
    tags=["Providers"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get(
    "",
    response_model=ProviderListResponse,
)
def list_providers_endpoint(
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ProviderListResponse:
    """List configured inference providers."""

    providers = provider_service.list_providers(session)

    return ProviderListResponse(
        items=[ProviderResponse.model_validate(provider) for provider in providers],
        total=len(providers),
    )


@router.get(
    "/{provider_id}",
    response_model=ProviderResponse,
)
def get_provider_endpoint(
    provider_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ProviderResponse:
    """Retrieve provider details."""

    provider = provider_service.get_provider(session, provider_id)

    return ProviderResponse.model_validate(provider)


@router.get(
    "/{provider_id}/health",
    response_model=ProviderHealthResponse,
)
async def check_provider_health_endpoint(
    provider_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ProviderHealthResponse:
    """Check whether an inference provider is reachable."""

    provider = provider_service.get_provider(session, provider_id)

    if not provider.is_enabled:
        return ProviderHealthResponse(
            provider_id=provider.id,
            provider_name=provider.name,
            healthy=False,
            model_count=0,
            error="Provider is disabled.",
        )

    try:
        adapter = provider_registry.get(provider.adapter_key)
        health = await adapter.check_health()
    except ProviderError as exc:
        return ProviderHealthResponse(
            provider_id=provider.id,
            provider_name=provider.name,
            healthy=False,
            model_count=0,
            error=str(exc),
        )

    return ProviderHealthResponse(
        provider_id=provider.id,
        provider_name=provider.name,
        healthy=health.healthy,
        model_count=health.model_count,
        error=health.error,
    )


@router.get(
    "/{provider_id}/models",
    response_model=ModelListResponse,
)
def list_provider_models_endpoint(
    provider_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ModelListResponse:
    """List models stored for a provider."""

    provider_service.get_provider(session, provider_id)

    models = model_service.list_models(
        session,
        provider_id=provider_id,
    )

    return ModelListResponse(
        items=[ModelResponse.model_validate(model) for model in models],
        total=len(models),
    )


@router.post(
    "/{provider_id}/models/sync",
    response_model=ProviderModelSyncResponse,
    status_code=status.HTTP_200_OK,
)
async def sync_provider_models_endpoint(
    provider_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ProviderModelSyncResponse:
    """Discover models from a provider and synchronize the database."""

    provider = provider_service.get_enabled_provider(
        session,
        provider_id,
    )

    discovered, created, updated = await model_service.sync_provider_models(
        session,
        provider,
    )

    return ProviderModelSyncResponse(
        provider_id=provider.id,
        discovered=discovered,
        created=created,
        updated=updated,
    )
