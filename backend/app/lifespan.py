from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import check_database_connection, engine
from app.services.inference_client import close_inference_client


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""

    check_database_connection()

    try:
        yield
    finally:
        await close_inference_client()
        engine.dispose()
