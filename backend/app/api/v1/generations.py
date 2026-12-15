
import asyncio
import json
import logging
from collections.abc import AsyncGenerator, AsyncIterator
from time import perf_counter
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.models.conversation import Conversation
from app.db.models.generation import Generation
from app.db.models.generation_event import GenerationEvent
from app.db.session import SessionFactory, get_db
from app.dependencies.authentication import CurrentUser
from app.inference.errors import ProviderError
from app.inference.schemas import StreamChunk
from app.schemas.generation import (
    GenerationEventListResponse,
    GenerationEventResponse,
    GenerationListResponse,
    GenerationRequest,
    GenerationResponse,
)
from app.services import generation_engine

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Generations"])

DatabaseSession = Annotated[Session, Depends(get_db)]

PUBLIC_PROVIDER_ERROR = "The inference provider could not complete the request."
PUBLIC_GENERATION_ERROR = "The AI response could not be completed."

def get_public_provider_error(code: str) -> str:
    """Return a safe, user-facing message for a provider error."""

    messages = {
        "ollama_unavailable": (
            "Ollama is unavailable. Make sure the Ollama service "
            "is running, then try again."
        ),
        "provider_unavailable": (
            "The inference provider is unavailable. "
            "Check that its service is running, then try again."
        ),
        "provider_timeout": (
            "The inference provider took too long to respond. "
            "Try again."
        ),
        "provider_http_error": (
            "The inference provider rejected or could not process "
            "the request. Check the provider configuration and try again."
        ),
    }

    return messages.get(
        code,
        "The inference provider could not complete the request.",
    )

def encode_sse(
    event: str,
    data: dict[str, object],
    sequence_number: int,
) -> str:
    return (
        f"id: {sequence_number}\n"
        f"event: {event}\n"
        f"data: {json.dumps(data)}\n\n"
    )


async def _monitor_cancellation(
    generation_id: UUID,
    cancellation: asyncio.Event,
) -> None:
    """Monitor database cancellation requests, including cross-process requests."""

    while not cancellation.is_set():
        await asyncio.sleep(0.25)

        if generation_engine.is_cancellation_requested(generation_id):
            cancellation.set()
            return


async def _cancel_pending_tasks(
    *tasks: asyncio.Task[Any] | None,
) -> None:
    """Cancel and await outstanding tasks before releasing their resources."""

    active_tasks = [task for task in tasks if task is not None]

    for task in active_tasks:
        if not task.done():
            task.cancel()

    if active_tasks:
        await asyncio.gather(*active_tasks, return_exceptions=True)


async def _close_provider_iterator(
    provider_iterator: AsyncGenerator[StreamChunk, None] | None,
    generation_id: UUID,
) -> None:
    """Close the provider stream without preventing generation cleanup."""

    if provider_iterator is None:
        return

    try:
        await provider_iterator.aclose()
    except Exception:
        logger.exception(
            "Could not close provider stream: generation_id=%s",
            generation_id,
        )


def _get_generation_events(
    generation_id: UUID,
    after_sequence: int,
    limit: int,
) -> list[GenerationEvent]:
    with SessionFactory() as session:
        return list(
            session.scalars(
                select(GenerationEvent)
                .where(
                    GenerationEvent.generation_id == generation_id,
                    GenerationEvent.sequence_number > after_sequence,
                )
                .order_by(GenerationEvent.sequence_number.asc())
                .limit(limit)
            ).all()
        )


def _get_generation_status(generation_id: UUID) -> str | None:
    with SessionFactory() as session:
        generation = session.get(Generation, generation_id)
        return generation.status if generation is not None else None


async def _replay_event_stream(
    generation_id: UUID,
    after_sequence: int = 0,
) -> AsyncIterator[str]:
    """Replay persisted events without owning or cancelling the generation."""

    last_sequence = after_sequence

    while True:
        events = _get_generation_events(
            generation_id,
            last_sequence,
            100,
        )

        for event in events:
            yield encode_sse(
                event.event_type,
                {
                    "generation_id": str(generation_id),
                    **event.payload,
                },
                event.sequence_number,
            )
            last_sequence = event.sequence_number

        current_status = _get_generation_status(generation_id)

        if current_status is None or current_status in {
            "completed",
            "failed",
            "cancelled",
        }:
            # Fetch once more to avoid missing a final event committed between
            # the previous event query and the status query.
            final_events = _get_generation_events(
                generation_id,
                last_sequence,
                100,
            )

            for event in final_events:
                yield encode_sse(
                    event.event_type,
                    {
                        "generation_id": str(generation_id),
                        **event.payload,
                    },
                    event.sequence_number,
                )
                last_sequence = event.sequence_number

            return

        await asyncio.sleep(0.25)


def stream_generation_response(
    prepared: generation_engine.PreparedGeneration,
    user_id: UUID,
) -> StreamingResponse:
    """Build the SSE response for a new or previously submitted generation."""

    generation_id = prepared.generation_id
    conversation_id = prepared.conversation_id

    if prepared.replay_only:
        return StreamingResponse(
            _replay_event_stream(generation_id),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    async def event_stream() -> AsyncIterator[str]:
        started_at = perf_counter()
        first_token_at: float | None = None

        generated_parts: list[str] = []
        input_tokens: int | None = None
        output_tokens: int | None = None
        finish_reason: str | None = None
        sequence_number = prepared.next_sequence

        cancellation = generation_engine.register_cancellation(generation_id)

        monitor_task = asyncio.create_task(
            _monitor_cancellation(generation_id, cancellation)
        )

        with SessionFactory() as stream_session:
            provider_iterator: AsyncGenerator[StreamChunk, None] | None = None
            pending_next_task: asyncio.Task[StreamChunk] | None = None
            pending_cancel_task: asyncio.Task[bool] | None = None

            try:
                started = generation_engine.start_generation(
                    stream_session,
                    generation_id,
                )

                if not started:
                    generation_engine.mark_generation_cancelled(
                        stream_session,
                        generation_id,
                        0,
                        sequence_number,
                    )

                    yield encode_sse(
                        "generation.cancelled",
                        {"generation_id": str(generation_id)},
                        sequence_number,
                    )
                    return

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

                provider_iterator = generation_engine.stream_provider_response(
                    prepared
                )

                while True:
                    if cancellation.is_set():
                        await _close_provider_iterator(
                            provider_iterator,
                            generation_id,
                        )

                        duration_ms = int(
                            (perf_counter() - started_at) * 1000
                        )

                        generation_engine.mark_generation_cancelled(
                            stream_session,
                            generation_id,
                            duration_ms,
                            sequence_number,
                        )

                        yield encode_sse(
                            "generation.cancelled",
                            {
                                "generation_id": str(generation_id),
                                "duration_ms": duration_ms,
                            },
                            sequence_number,
                        )
                        return

                    pending_next_task = asyncio.create_task(
                        anext(provider_iterator)
                    )

                    pending_cancel_task = asyncio.create_task(
                        cancellation.wait()
                    )

                    try:
                        done, _ = await asyncio.wait(
                            {
                                pending_next_task,
                                pending_cancel_task,
                            },
                            return_when=asyncio.FIRST_COMPLETED,
                        )

                    except asyncio.CancelledError:
                        # The SSE client disconnected. Stop both child tasks
                        # before allowing the provider stream to be closed.
                        await _cancel_pending_tasks(
                            pending_next_task,
                            pending_cancel_task,
                        )

                        pending_next_task = None
                        pending_cancel_task = None

                        raise

                    if (
                        pending_cancel_task in done
                        and cancellation.is_set()
                    ):
                        await _cancel_pending_tasks(
                            pending_next_task,
                            pending_cancel_task,
                        )

                        pending_next_task = None
                        pending_cancel_task = None

                        await _close_provider_iterator(
                            provider_iterator,
                            generation_id,
                        )

                        duration_ms = int(
                            (perf_counter() - started_at) * 1000
                        )

                        generation_engine.mark_generation_cancelled(
                            stream_session,
                            generation_id,
                            duration_ms,
                            sequence_number,
                        )

                        yield encode_sse(
                            "generation.cancelled",
                            {
                                "generation_id": str(generation_id),
                                "duration_ms": duration_ms,
                            },
                            sequence_number,
                        )
                        return

                    # The provider returned a chunk first. Stop waiting for
                    # cancellation before processing that chunk.
                    if pending_cancel_task is not None:
                        pending_cancel_task.cancel()

                        await asyncio.gather(
                            pending_cancel_task,
                            return_exceptions=True,
                        )

                        pending_cancel_task = None

                    try:
                        chunk = pending_next_task.result()

                    except StopAsyncIteration:
                        pending_next_task = None
                        break

                    pending_next_task = None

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

                    # Persist partial output as generation progresses.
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

                duration_ms = int(
                    (perf_counter() - started_at) * 1000
                )

                ttft_ms = (
                    int((first_token_at - started_at) * 1000)
                    if first_token_at is not None
                    else None
                )

                content = "".join(generated_parts)

                generation, assistant_message = (
                    generation_engine.complete_generation(
                        stream_session,
                        generation_id,
                        content,
                        duration_ms,
                        ttft_ms,
                        input_tokens,
                        output_tokens,
                        finish_reason,
                        sequence_number,
                    )
                )

                yield encode_sse(
                    "generation.completed",
                    {
                        "generation_id": str(generation.id),
                        "message": {
                            "id": str(assistant_message.id),
                            "conversation_id": str(
                                assistant_message.conversation_id
                            ),
                            "role": assistant_message.role,
                            "content": assistant_message.content,
                            "status": assistant_message.status,
                            "created_at": (
                                assistant_message.created_at.isoformat()
                            ),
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
                # A disconnected SSE client must stop the actual generation,
                # not just stop receiving its output.
                cancellation.set()

                await _cancel_pending_tasks(
                    pending_next_task,
                    pending_cancel_task,
                )

                pending_next_task = None
                pending_cancel_task = None

                await _close_provider_iterator(
                    provider_iterator,
                    generation_id,
                )

                duration_ms = int(
                    (perf_counter() - started_at) * 1000
                )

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
                        "Could not persist cancellation: generation_id=%s",
                        generation_id,
                    )

                raise

            except ProviderError as exc:
                logger.warning(
                    "Provider error: generation_id=%s code=%s",
                    generation_id,
                    exc.code,
                )

                duration_ms = int(
                    (perf_counter() - started_at) * 1000
                )

                stream_session.rollback()

                public_message = get_public_provider_error(exc.code)

                generation_engine.fail_generation(
                    stream_session,
                    generation_id,
                    duration_ms,
                    exc.code,
                    public_message,
                    sequence_number,
                )

                yield encode_sse(
                    "generation.failed",
                    {
                        "generation_id": str(generation_id),
                        "code": exc.code,
                        "message": public_message,
                    },
                    sequence_number,
                )

            except Exception:
                logger.exception(
                    "Generation failed: generation_id=%s user_id=%s",
                    generation_id,
                    user_id,
                )

                duration_ms = int(
                    (perf_counter() - started_at) * 1000
                )

                stream_session.rollback()

                generation_engine.fail_generation(
                    stream_session,
                    generation_id,
                    duration_ms,
                    "generation_failed",
                    PUBLIC_GENERATION_ERROR,
                    sequence_number,
                )

                yield encode_sse(
                    "generation.failed",
                    {
                        "generation_id": str(generation_id),
                        "code": "generation_failed",
                        "message": PUBLIC_GENERATION_ERROR,
                    },
                    sequence_number,
                )

            finally:
                # Defensive cleanup for normal completion and unexpected errors.
                await _cancel_pending_tasks(
                    pending_next_task,
                    pending_cancel_task,
                )

                await _close_provider_iterator(
                    provider_iterator,
                    generation_id,
                )

                monitor_task.cancel()

                await asyncio.gather(
                    monitor_task,
                    return_exceptions=True,
                )

                generation_engine.unregister_cancellation(generation_id)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/conversations/{conversation_id}/generations/stream",
)
def stream_generation_endpoint(
    conversation_id: UUID,
    data: GenerationRequest,
    session: DatabaseSession,
    current_user: CurrentUser,
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key", max_length=128),
    ] = None,
) -> StreamingResponse:
    prepared = generation_engine.prepare_generation(
        session,
        current_user,
        conversation_id,
        data,
        idempotency_key,
    )

    return stream_generation_response(
        prepared,
        current_user.id,
    )


@router.get(
    "/generations/{generation_id}",
    response_model=GenerationResponse,
)
def get_generation_endpoint(
    generation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> GenerationResponse:
    generation = generation_engine.get_owned_generation(
        session,
        current_user,
        generation_id,
    )

    return GenerationResponse.model_validate(generation)


@router.get(
    "/generations/{generation_id}/events",
    response_model=GenerationEventListResponse,
)
def list_generation_events_endpoint(
    generation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
    after_sequence: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> GenerationEventListResponse:
    generation_engine.get_owned_generation(
        session,
        current_user,
        generation_id,
    )

    events = list(
        session.scalars(
            select(GenerationEvent)
            .where(
                GenerationEvent.generation_id == generation_id,
                GenerationEvent.sequence_number > after_sequence,
            )
            .order_by(GenerationEvent.sequence_number.asc())
            .limit(limit + 1)
        ).all()
    )

    has_more = len(events) > limit
    events = events[:limit]

    last_sequence = (
        events[-1].sequence_number
        if events
        else after_sequence
    )

    return GenerationEventListResponse(
        items=[
            GenerationEventResponse.model_validate(event)
            for event in events
        ],
        last_sequence=last_sequence,
        has_more=has_more,
    )


@router.post(
    "/generations/{generation_id}/cancel",
    response_model=GenerationResponse,
)
async def cancel_generation_endpoint(
    generation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> GenerationResponse:
    generation = generation_engine.get_owned_generation(
        session,
        current_user,
        generation_id,
    )

    generation_engine.request_generation_cancellation(
        session,
        generation,
    )

    session.refresh(generation)

    return GenerationResponse.model_validate(generation)


@router.post(
    "/generations/{generation_id}/retry",
)
def retry_generation_endpoint(
    generation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key", max_length=128),
    ] = None,
) -> StreamingResponse:
    original = generation_engine.get_owned_generation(
        session,
        current_user,
        generation_id,
    )

    prepared = generation_engine.prepare_retry(
        session,
        current_user,
        original,
        idempotency_key,
    )

    return stream_generation_response(
        prepared,
        current_user.id,
    )


@router.get(
    "/conversations/{conversation_id}/generations",
    response_model=GenerationListResponse,
)
def list_conversation_generations_endpoint(
    conversation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> GenerationListResponse:
    conversation = session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
    )

    if conversation is None:
        raise NotFoundError("Conversation not found.")

    filters = [
        Generation.conversation_id == conversation_id,
        Generation.user_id == current_user.id,
    ]

    total = (
        session.scalar(
            select(func.count())
            .select_from(Generation)
            .where(*filters)
        )
        or 0
    )

    generations = list(
        session.scalars(
            select(Generation)
            .where(*filters)
            .order_by(Generation.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )

    return GenerationListResponse(
        items=[
            GenerationResponse.model_validate(item)
            for item in generations
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
