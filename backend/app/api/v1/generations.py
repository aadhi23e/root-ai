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
from app.inference.errors import ProviderError
from app.schemas.generation import GenerationRequest
from app.services import generation_engine

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/conversations",
    tags=["Generations"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


def encode_sse(
    event: str,
    data: dict[str, object],
    sequence_number: int,
) -> str:
    """Encode a server-sent event with its sequence number."""

    return f"id: {sequence_number}\nevent: {event}\ndata: {json.dumps(data)}\n\n"


@router.post(
    "/{conversation_id}/generations/stream",
)
def stream_generation_endpoint(
    conversation_id: UUID,
    data: GenerationRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> StreamingResponse:
    """Generate and stream an AI response."""

    prepared = generation_engine.prepare_generation(
        session,
        current_user,
        conversation_id,
        data,
    )

    generation_id = prepared.generation_id
    user_id = current_user.id

    async def event_stream() -> AsyncIterator[str]:
        started_at = perf_counter()
        first_token_at: float | None = None

        generated_parts: list[str] = []
        input_tokens: int | None = None
        output_tokens: int | None = None
        finish_reason: str | None = None

        sequence_number = prepared.next_sequence

        with SessionFactory() as stream_session:
            try:
                generation_engine.start_generation(
                    stream_session,
                    generation_id,
                )

                generation_engine.append_generation_event(
                    stream_session,
                    generation_id,
                    sequence_number,
                    "generation.started",
                    {
                        "generation_id": str(generation_id),
                        "model": prepared.model_identifier,
                    },
                )
                stream_session.commit()

                yield encode_sse(
                    "generation.started",
                    {
                        "generation_id": str(generation_id),
                        "conversation_id": str(conversation_id),
                        "model": prepared.model_identifier,
                    },
                    sequence_number,
                )

                sequence_number += 1

                async for chunk in generation_engine.stream_provider_response(prepared):
                    if chunk.input_tokens is not None:
                        input_tokens = chunk.input_tokens

                    if chunk.output_tokens is not None:
                        output_tokens = chunk.output_tokens

                    if chunk.finish_reason is not None:
                        finish_reason = chunk.finish_reason

                    if not chunk.content:
                        continue

                    if first_token_at is None:
                        first_token_at = perf_counter()

                    generated_parts.append(chunk.content)
                    content = "".join(generated_parts)

                    generation_engine.update_generation_progress(
                        stream_session,
                        generation_id,
                        content,
                        sequence_number,
                        chunk.content,
                    )

                    yield encode_sse(
                        "generation.delta",
                        {
                            "generation_id": str(generation_id),
                            "content": chunk.content,
                        },
                        sequence_number,
                    )

                    sequence_number += 1

                duration_ms = int((perf_counter() - started_at) * 1000)

                time_to_first_token_ms = (
                    int((first_token_at - started_at) * 1000)
                    if first_token_at is not None
                    else None
                )

                content = "".join(generated_parts)

                generation, assistant_message = generation_engine.complete_generation(
                    stream_session,
                    generation_id,
                    content,
                    duration_ms,
                    time_to_first_token_ms,
                    input_tokens,
                    output_tokens,
                    finish_reason,
                    sequence_number,
                )

                yield encode_sse(
                    "generation.completed",
                    {
                        "generation_id": str(generation.id),
                        "message": {
                            "id": str(assistant_message.id),
                            "conversation_id": str(assistant_message.conversation_id),
                            "role": assistant_message.role,
                            "content": assistant_message.content,
                            "status": assistant_message.status,
                            "created_at": assistant_message.created_at.isoformat(),
                        },
                        "usage": {
                            "input_tokens": generation.input_tokens,
                            "output_tokens": generation.output_tokens,
                        },
                        "metrics": {
                            "duration_ms": generation.duration_ms,
                            "time_to_first_token_ms": (
                                generation.time_to_first_token_ms
                            ),
                        },
                        "finish_reason": generation.finish_reason,
                    },
                    sequence_number,
                )

            except asyncio.CancelledError:
                duration_ms = int((perf_counter() - started_at) * 1000)

                try:
                    stream_session.rollback()

                    generation_engine.mark_generation_cancelled(
                        stream_session,
                        generation_id,
                        duration_ms,
                        sequence_number,
                    )
                except Exception:
                    logger.exception(
                        "Could not mark generation as cancelled: generation_id=%s",
                        generation_id,
                    )

                raise

            except ProviderError as exc:
                logger.warning(
                    "Provider error during generation: generation_id=%s code=%s",
                    generation_id,
                    exc.code,
                )

                duration_ms = int((perf_counter() - started_at) * 1000)

                try:
                    stream_session.rollback()

                    generation_engine.fail_generation(
                        stream_session,
                        generation_id,
                        duration_ms,
                        exc.code,
                        "The inference provider could not complete the request.",
                        sequence_number,
                    )
                except Exception:
                    logger.exception(
                        "Could not persist provider failure: generation_id=%s",
                        generation_id,
                    )

                yield encode_sse(
                    "generation.failed",
                    {
                        "generation_id": str(generation_id),
                        "code": exc.code,
                        "message": (
                            "The inference provider could not complete the request."
                        ),
                    },
                    sequence_number,
                )

            except Exception:
                logger.exception(
                    "Generation failed: generation_id=%s user_id=%s",
                    generation_id,
                    user_id,
                )

                duration_ms = int((perf_counter() - started_at) * 1000)

                try:
                    stream_session.rollback()

                    generation_engine.fail_generation(
                        stream_session,
                        generation_id,
                        duration_ms,
                        "generation_failed",
                        "The AI response could not be completed.",
                        sequence_number,
                    )
                except Exception:
                    logger.exception(
                        "Could not persist generation failure: generation_id=%s",
                        generation_id,
                    )

                yield encode_sse(
                    "generation.failed",
                    {
                        "generation_id": str(generation_id),
                        "code": "generation_failed",
                        "message": "The AI response could not be completed.",
                    },
                    sequence_number,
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
