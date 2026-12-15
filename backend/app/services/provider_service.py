from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.provider import Provider
from app.inference.registry import provider_registry

PROVIDER_DETAILS: dict[str, tuple[str, str]] = {
    "vllm": ("vLLM", "self_hosted"),
    "ollama": ("Ollama", "local"),
}


def ensure_provider_records(session: Session) -> None:
    """Ensure registered adapters have corresponding database records."""

    existing = {
        provider.adapter_key: provider
        for provider in session.scalars(select(Provider)).all()
    }

    created = False

    for adapter_key in provider_registry.keys():
        if adapter_key in existing:
            continue

        details = PROVIDER_DETAILS.get(adapter_key)

        if details is None:
            continue

        name, provider_type = details

        session.add(
            Provider(
                name=name,
                provider_type=provider_type,
                adapter_key=adapter_key,
                is_enabled=True,
            )
        )
        created = True

    if created:
        session.commit()


def list_providers(session: Session) -> list[Provider]:
    """Return all registered providers."""

    ensure_provider_records(session)

    statement = select(Provider).order_by(Provider.name.asc())

    return list(session.scalars(statement).all())


def get_provider(session: Session, provider_id: UUID) -> Provider:
    """Retrieve a provider by its database ID."""

    ensure_provider_records(session)

    provider = session.get(Provider, provider_id)

    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found.",
        )

    return provider


def get_enabled_provider(session: Session, provider_id: UUID) -> Provider:
    """Retrieve an enabled provider."""

    provider = get_provider(session, provider_id)

    if not provider.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Provider is disabled.",
        )

    return provider
