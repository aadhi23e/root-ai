from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.model import Model
from app.db.models.provider import Provider
from app.inference.errors import ProviderError
from app.inference.registry import provider_registry
from app.inference.schemas import ProviderModel


def list_models(
    session: Session,
    provider_id: UUID | None = None,
    enabled_only: bool = True,
) -> list[Model]:
    """List models, optionally filtered by provider."""

    statement = select(Model)

    if provider_id is not None:
        statement = statement.where(Model.provider_id == provider_id)

    if enabled_only:
        statement = statement.where(Model.is_enabled.is_(True))

    statement = statement.order_by(Model.display_name.asc())

    return list(session.scalars(statement).all())


def get_model(session: Session, model_id: UUID) -> Model:
    """Retrieve a model by its database ID."""

    model = session.get(Model, model_id)

    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found.",
        )

    return model


def _create_model(
    provider: Provider,
    discovered_model: ProviderModel,
) -> Model:
    metadata: dict[str, object] | None = None

    if discovered_model.owned_by is not None:
        metadata = {"owned_by": discovered_model.owned_by}

    return Model(
        provider_id=provider.id,
        model_identifier=discovered_model.identifier,
        display_name=discovered_model.identifier,
        model_metadata=metadata,
        supports_streaming=True,
        is_enabled=True,
    )


async def sync_provider_models(
    session: Session,
    provider: Provider,
) -> tuple[int, int, int]:
    """Discover provider models and synchronize them into the database."""

    try:
        adapter = provider_registry.get(provider.adapter_key)
        discovered_models = await adapter.list_models()
    except ProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": exc.code,
                "message": str(exc),
            },
        ) from exc

    existing_models = {
        model.model_identifier: model
        for model in session.scalars(
            select(Model).where(Model.provider_id == provider.id)
        ).all()
    }

    created = 0
    updated = 0

    for discovered_model in discovered_models:
        model = existing_models.get(discovered_model.identifier)

        if model is None:
            session.add(_create_model(provider, discovered_model))
            created += 1
            continue

        if discovered_model.owned_by is not None:
            model_metadata = model.model_metadata or {}
            model_metadata["owned_by"] = discovered_model.owned_by
            model.model_metadata = model_metadata

        model.is_enabled = True
        updated += 1

    try:
        session.commit()
    except Exception:
        session.rollback()
        raise

    return len(discovered_models), created, updated
