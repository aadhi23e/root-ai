
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import check_database_connection, engine
from app.inference.registry import provider_registry
from app.services.generation_engine import recover_abandoned_generations


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""

    check_database_connection()
    provider_registry.initialize()

    try:
        # This recovery strategy assumes a single API worker.
        recover_abandoned_generations()
        yield
    finally:
        await provider_registry.close()
        engine.dispose()
