import asyncio
import json
import logging
from collections.abc import AsyncIterator
from time import perf_counter
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import SessionFactory, get_db
from app.dependencies.authentication import CurrentUser
from app.schemas.generation import GenerationRequest
from app.services.generation_service import (
    GenerationService,
    get_generation_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/conversations",
    tags=["Generations"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]
GenerationServiceDependency = Annotated[
    GenerationService,
    Depends(get_generation_service),
]


def encode_sse(event: str, data: dict[str, object]) -> str:
    """Encode one server-sent event."""

    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post(
    "/{conversation_id}/generations/stream",
)
def stream_generation_endpoint(
    conversation_id: UUID,
    data: GenerationRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
    generation_service: GenerationServiceDependency,
) -> StreamingResponse:
    """Generate an assistant response and stream it using SSE."""

    generation, context = generation_service.prepare_generation(
        session,
        current_user,
        conversation_id,
        data,
    )

    generation_id = generation.id
    user_id = current_user.id

    async def event_stream() -> AsyncIterator[str]:
        started_at = perf_counter()
        first_token_at: float | None = None
        generated_parts: list[str] = []

        yield encode_sse(
            "start",
            {
                "generation_id": str(generation_id),
                "conversation_id": str(conversation_id),
            },
        )

        try:
            async for token in generation_service.stream_tokens(context, data):
                if first_token_at is None:
                    first_token_at = perf_counter()

                generated_parts.append(token)

                yield encode_sse(
                    "token",
                    {
                        "generation_id": str(generation_id),
                        "content": token,
                    },
                )

            duration_ms = int((perf_counter() - started_at) * 1000)
            time_to_first_token_ms = (
                int((first_token_at - started_at) * 1000)
                if first_token_at is not None
                else None
            )

            content = "".join(generated_parts)

            with SessionFactory() as completion_session:
                assistant_message, completed_generation = (
                    generation_service.complete_generation(
                        completion_session,
                        generation_id,
                        content,
                        duration_ms,
                        time_to_first_token_ms,
                    )
                )

            yield encode_sse(
                "done",
                {
                    "generation_id": str(completed_generation.id),
                    "message": {
                        "id": str(assistant_message.id),
                        "role": assistant_message.role,
                        "content": assistant_message.content,
                        "status": assistant_message.status,
                        "created_at": assistant_message.created_at.isoformat(),
                    },
                    "metrics": {
                        "duration_ms": completed_generation.duration_ms,
                        "time_to_first_token_ms": (
                            completed_generation.time_to_first_token_ms
                        ),
                    },
                },
            )

        except asyncio.CancelledError:
            duration_ms = int((perf_counter() - started_at) * 1000)

            try:
                with SessionFactory() as cancellation_session:
                    generation_service.cancel_generation(
                        cancellation_session,
                        generation_id,
                        duration_ms,
                    )
            except Exception:
                logger.exception(
                    "Could not mark generation as cancelled: generation_id=%s",
                    generation_id,
                )

            raise

        except Exception:
            duration_ms = int((perf_counter() - started_at) * 1000)

            logger.exception(
                "Streaming generation failed: generation_id=%s user_id=%s",
                generation_id,
                user_id,
            )

            try:
                with SessionFactory() as failure_session:
                    generation_service.fail_generation(
                        failure_session,
                        generation_id,
                        duration_ms,
                        "generation_failed",
                        "The AI response could not be completed.",
                    )
            except Exception:
                logger.exception(
                    "Could not mark generation as failed: generation_id=%s",
                    generation_id,
                )

            yield encode_sse(
                "error",
                {
                    "generation_id": str(generation_id),
                    "code": "generation_failed",
                    "message": "The AI response could not be completed.",
                },
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
