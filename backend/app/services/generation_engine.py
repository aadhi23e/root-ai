import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.db.models.conversation import Conversation
from app.db.models.generation import Generation
from app.db.models.generation_event import GenerationEvent
from app.db.models.message import Message
from app.db.models.model import Model
from app.db.models.provider import Provider
from app.db.models.user import User
from app.dependencies.authentication import CurrentUser
from app.inference.base import InferenceProvider
from app.inference.errors import ProviderError
from app.inference.registry import provider_registry
from app.inference.schemas import ChatMessage, StreamChunk
from app.schemas.generation import GenerationRequest
from app.services import conversation_service

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PreparedGeneration:
    """Resolved information required to execute a generation."""

    generation_id: UUID
    conversation_id: UUID
    model_identifier: str
    adapter: InferenceProvider
    messages: list[ChatMessage]
    temperature: float
    max_output_tokens: int
    next_sequence: int


def _raise_provider_unavailable(exc: ProviderError) -> None:
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "code": exc.code,
            "message": str(exc),
        },
    ) from exc


def _resolve_model_and_provider(
    session: Session,
    model_id: UUID,
) -> tuple[Model, Provider, InferenceProvider]:
    model = session.scalar(
        select(Model).where(
            Model.id == model_id,
            Model.is_enabled.is_(True),
        )
    )

    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found or disabled.",
        )

    provider = session.get(Provider, model.provider_id)

    if provider is None or not provider.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The model's provider is unavailable or disabled.",
        )

    try:
        adapter = provider_registry.get(provider.adapter_key)
    except ProviderError as exc:
        _raise_provider_unavailable(exc)

    if not model.supports_streaming:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The selected model does not support streaming.",
        )

    return model, provider, adapter


def _load_conversation_history(
    session: Session,
    conversation_id: UUID,
) -> list[ChatMessage]:
    messages = session.scalars(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.status == "completed",
            Message.role.in_(["system", "user", "assistant"]),
        )
        .order_by(
            Message.created_at.asc(),
            Message.id.asc(),
        )
    ).all()

    return [
        ChatMessage(
            role=message.role,
            content=message.content,
        )
        for message in messages
    ]


def prepare_generation(
    session: Session,
    user: CurrentUser,
    conversation_id: UUID,
    data: GenerationRequest,
) -> PreparedGeneration:
    """Validate and persist the initial generation records."""

    conversation = conversation_service.get_conversation(
        session,
        user,
        conversation_id,
    )

    if conversation.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot generate a response in an archived conversation.",
        )

    model, provider, adapter = _resolve_model_and_provider(
        session,
        data.model_id,
    )

    active_generation = session.scalar(
        select(Generation.id).where(
            Generation.conversation_id == conversation_id,
            Generation.status.in_(["queued", "running"]),
        )
    )

    if active_generation is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A generation is already active in this conversation.",
        )

    if (
        model.max_output_tokens is not None
        and data.max_output_tokens > model.max_output_tokens
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Requested max_output_tokens exceeds the selected "
                "model's configured limit."
            ),
        )

    history = _load_conversation_history(
        session,
        conversation_id,
    )

    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=data.message,
        status="completed",
    )

    session.add(user_message)
    session.flush()

    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content="",
        status="pending",
        parent_message_id=user_message.id,
    )

    session.add(assistant_message)
    session.flush()

    generation = Generation(
        user_id=user.id,
        conversation_id=conversation_id,
        provider_id=provider.id,
        model_id=model.id,
        user_message_id=user_message.id,
        assistant_message_id=assistant_message.id,
        status="queued",
        temperature=data.temperature,
        max_output_tokens=data.max_output_tokens,
        generation_parameters={
            "temperature": data.temperature,
            "max_output_tokens": data.max_output_tokens,
        },
    )

    session.add(generation)

    conversation.last_message_at = utc_now()

    try:
        session.flush()

        session.add(
            GenerationEvent(
                generation_id=generation.id,
                sequence_number=1,
                event_type="generation.queued",
                payload={
                    "generation_id": str(generation.id),
                    "model_id": str(model.id),
                },
            )
        )

        session.commit()
    except IntegrityError as exc:
        session.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another generation is already active in this conversation.",
        ) from exc
    except Exception:
        session.rollback()
        raise

    messages = [
        *history,
        ChatMessage(
            role="user",
            content=data.message,
        ),
    ]

    logger.info(
        "Generation queued: generation_id=%s conversation_id=%s user_id=%s model_id=%s",
        generation.id,
        conversation_id,
        user.id,
        model.id,
    )

    return PreparedGeneration(
        generation_id=generation.id,
        conversation_id=conversation_id,
        model_identifier=model.model_identifier,
        adapter=adapter,
        messages=messages,
        temperature=data.temperature,
        max_output_tokens=data.max_output_tokens,
        next_sequence=2,
    )


def append_generation_event(
    session: Session,
    generation_id: UUID,
    sequence_number: int,
    event_type: str,
    payload: dict[str, object],
) -> None:
    """Persist an ordered generation event."""

    session.add(
        GenerationEvent(
            generation_id=generation_id,
            sequence_number=sequence_number,
            event_type=event_type,
            payload=payload,
        )
    )


def start_generation(
    session: Session,
    generation_id: UUID,
) -> None:
    """Move a queued generation into the running state."""

    generation = session.get(Generation, generation_id)

    if generation is None:
        raise RuntimeError("Generation record not found.")

    generation.status = "running"
    generation.started_at = utc_now()

    session.commit()


def update_generation_progress(
    session: Session,
    generation_id: UUID,
    content: str,
    sequence_number: int,
    delta: str,
) -> None:
    """Persist generated content and its corresponding event."""

    generation = session.get(Generation, generation_id)

    if generation is None or generation.assistant_message_id is None:
        raise RuntimeError("Generation assistant message not found.")

    assistant_message = session.get(
        Message,
        generation.assistant_message_id,
    )

    if assistant_message is None:
        raise RuntimeError("Assistant message not found.")

    assistant_message.content = content

    append_generation_event(
        session,
        generation_id,
        sequence_number,
        "generation.delta",
        {"content": delta},
    )

    session.commit()


def complete_generation(
    session: Session,
    generation_id: UUID,
    content: str,
    duration_ms: int,
    time_to_first_token_ms: int | None,
    input_tokens: int | None,
    output_tokens: int | None,
    finish_reason: str | None,
    sequence_number: int,
) -> tuple[Generation, Message]:
    """Persist the final assistant response and completion metrics."""

    generation = session.get(Generation, generation_id)

    if generation is None or generation.assistant_message_id is None:
        raise RuntimeError("Generation record not found.")

    assistant_message = session.get(
        Message,
        generation.assistant_message_id,
    )

    if assistant_message is None:
        raise RuntimeError("Assistant message not found.")

    now = utc_now()

    assistant_message.content = content
    assistant_message.status = "completed"

    generation.status = "completed"
    generation.completed_at = now
    generation.duration_ms = duration_ms
    generation.time_to_first_token_ms = time_to_first_token_ms
    generation.input_tokens = input_tokens
    generation.output_tokens = output_tokens
    generation.finish_reason = finish_reason

    append_generation_event(
        session,
        generation_id,
        sequence_number,
        "generation.completed",
        {
            "duration_ms": duration_ms,
            "time_to_first_token_ms": time_to_first_token_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "finish_reason": finish_reason,
        },
    )

    conversation = session.get(
        Conversation,
        generation.conversation_id,
    )

    if conversation is not None:
        conversation.last_message_at = now

    session.commit()
    session.refresh(generation)
    session.refresh(assistant_message)

    return generation, assistant_message


def fail_generation(
    session: Session,
    generation_id: UUID,
    duration_ms: int,
    error_code: str,
    error_message: str,
    sequence_number: int,
) -> None:
    """Persist a failed generation without exposing internal errors."""

    generation = session.get(Generation, generation_id)

    if generation is None:
        return

    generation.status = "failed"
    generation.completed_at = utc_now()
    generation.duration_ms = duration_ms
    generation.error_code = error_code
    generation.error_message = error_message

    if generation.assistant_message_id is not None:
        assistant_message = session.get(
            Message,
            generation.assistant_message_id,
        )

        if assistant_message is not None:
            assistant_message.status = "failed"

    append_generation_event(
        session,
        generation_id,
        sequence_number,
        "generation.failed",
        {
            "code": error_code,
            "message": error_message,
        },
    )

    session.commit()


def mark_generation_cancelled(
    session: Session,
    generation_id: UUID,
    duration_ms: int,
    sequence_number: int,
) -> None:
    """Mark a generation cancelled when its streaming task is interrupted."""

    generation = session.get(Generation, generation_id)

    if generation is None:
        return

    generation.status = "cancelled"
    generation.completed_at = utc_now()
    generation.duration_ms = duration_ms

    if generation.assistant_message_id is not None:
        assistant_message = session.get(
            Message,
            generation.assistant_message_id,
        )

        if assistant_message is not None:
            assistant_message.status = "failed"

    append_generation_event(
        session,
        generation_id,
        sequence_number,
        "generation.cancelled",
        {"duration_ms": duration_ms},
    )

    session.commit()


async def stream_provider_response(
    prepared: PreparedGeneration,
) -> AsyncIterator[StreamChunk]:
    """Stream response chunks from the selected inference adapter."""

    async for chunk in prepared.adapter.stream_chat(
        model=prepared.model_identifier,
        messages=prepared.messages,
        temperature=prepared.temperature,
        max_output_tokens=prepared.max_output_tokens,
    ):
        yield chunk
