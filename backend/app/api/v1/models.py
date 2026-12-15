from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.authentication import CurrentUser
from app.schemas.model import ModelListResponse, ModelResponse
from app.services import model_service

router = APIRouter(
    prefix="/models",
    tags=["Models"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get(
    "",
    response_model=ModelListResponse,
)
def list_models_endpoint(
    session: DatabaseSession,
    current_user: CurrentUser,
    provider_id: UUID | None = None,
    enabled_only: Annotated[bool, Query()] = True,
) -> ModelListResponse:
    """List available models."""

    models = model_service.list_models(
        session,
        provider_id=provider_id,
        enabled_only=enabled_only,
    )

    return ModelListResponse(
        items=[ModelResponse.model_validate(model) for model in models],
        total=len(models),
    )


@router.get(
    "/{model_id}",
    response_model=ModelResponse,
)
def get_model_endpoint(
    model_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ModelResponse:
    """Retrieve model details."""

    model = model_service.get_model(session, model_id)

    return ModelResponse.model_validate(model)
