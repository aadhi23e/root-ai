import asyncio
import logging
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ConflictError, NotFoundError
from app.core.time import utc_now
from app.db.models.conversation import Conversation
from app.db.models.generation import Generation
from app.db.models.generation_event import GenerationEvent
from app.db.models.message import Message
from app.db.models.model import Model
from app.db.models.provider import Provider
from app.db.models.user import User
from app.db.session import SessionFactory
from app.inference.base import InferenceProvider
from app.inference.errors import ProviderError
from app.inference.registry import provider_registry
from app.inference.schemas import ChatMessage, StreamChunk
from app.schemas.generation import GenerationRequest
from app.services import conversation_service

logger = logging.getLogger(__name__)

_active_cancellations: dict[UUID, asyncio.Event] = {}

TERMINAL_STATUSES = {"completed", "failed", "cancelled"}
ACTIVE_STATUSES = {"queued", "running"}


@dataclass(frozen=True, slots=True)
class PreparedGeneration:
    generation_id: UUID
    conversation_id: UUID
    model_identifier: str
    adapter: InferenceProvider | None
    messages: list[ChatMessage]
    temperature: float
    max_output_tokens: int
    next_sequence: int
    replay_only: bool = False


def register_cancellation(generation_id: UUID) -> asyncio.Event:
    event = asyncio.Event()
    _active_cancellations[generation_id] = event
    return event


def unregister_cancellation(generation_id: UUID) -> None:
    _active_cancellations.pop(generation_id, None)


def signal_cancellation(generation_id: UUID) -> None:
    event = _active_cancellations.get(generation_id)
    if event is not None:
        event.set()


def recover_abandoned_generations() -> int:
    """
    Mark queued/running generations from a previous API process as failed.

    This is intended for a single-worker deployment. A multi-worker deployment
    needs worker ownership or leases before it can safely recover active rows.
    """

    recovered_count = 0

    with SessionFactory() as session:
        generations = list(
            session.scalars(
                select(Generation).where(
                    Generation.status.in_(ACTIVE_STATUSES)
                )
            ).all()
        )

        for generation in generations:
            last_sequence = (
                session.scalar(
                    select(func.max(GenerationEvent.sequence_number)).where(
                        GenerationEvent.generation_id == generation.id
                    )
                )
                or 0
            )

            generation.status = "failed"
            generation.completed_at = utc_now()
            generation.error_code = "backend_restarted"
            generation.error_message = (
                "The backend restarted before this generation finished. "
                "Please retry the generation."
            )

            if generation.assistant_message_id is not None:
                assistant = session.get(
                    Message,
                    generation.assistant_message_id,
                )
                if assistant is not None and assistant.status == "pending":
                    assistant.status = "failed"

            session.add(
                GenerationEvent(
                    generation_id=generation.id,
                    sequence_number=last_sequence + 1,
                    event_type="generation.failed",
                    payload={
                        "code": "backend_restarted",
                        "message": generation.error_message,
                    },
                )
            )

            recovered_count += 1

        if recovered_count:
            session.commit()
            logger.warning(
                "Recovered %s abandoned generation(s) after backend startup.",
                recovered_count,
            )

    return recovered_count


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
        raise NotFoundError("Model not found or disabled.", "model_not_found")

    provider = session.get(Provider, model.provider_id)
    if provider is None or not provider.is_enabled:
        raise ConflictError(
            "The model's provider is unavailable or disabled.",
            "provider_unavailable",
        )

    try:
        adapter = provider_registry.get(provider.adapter_key)
    except ProviderError as exc:
        raise AppException(
            "The configured inference provider is unavailable.",
            503,
            exc.code,
        ) from exc

    if not model.supports_streaming:
        raise ConflictError(
            "The selected model does not support streaming.",
            "streaming_not_supported",
        )

    return model, provider, adapter


def get_owned_generation(
    session: Session,
    user: User,
    generation_id: UUID,
) -> Generation:
    generation = session.scalar(
        select(Generation)
        .join(
            Conversation,
            Conversation.id == Generation.conversation_id,
        )
        .where(
            Generation.id == generation_id,
            Generation.user_id == user.id,
            Conversation.user_id == user.id,
        )
    )
    if generation is None:
        raise NotFoundError("Generation not found.")
    return generation


def get_owned_message(
    session: Session,
    user: User,
    message_id: UUID,
) -> Message:
    message = session.scalar(
        select(Message)
        .join(
            Conversation,
            Conversation.id == Message.conversation_id,
        )
        .where(
            Message.id == message_id,
            Conversation.user_id == user.id,
        )
    )
    if message is None:
        raise NotFoundError("Message not found.")
    return message


def _load_conversation_history(
    session: Session,
    conversation_id: UUID,
    before_message_id: UUID | None = None,
) -> list[ChatMessage]:
    query = select(Message).where(
        Message.conversation_id == conversation_id,
        Message.status == "completed",
        Message.role.in_(["system", "user", "assistant"]),
    )

    if before_message_id is not None:
        target = session.get(Message, before_message_id)
        if target is None:
            raise NotFoundError("Message not found.")

        query = query.where(
            (Message.created_at < target.created_at)
            | (
                (Message.created_at == target.created_at)
                & (Message.id < target.id)
            )
        )

    messages = session.scalars(
        query.order_by(Message.created_at.asc(), Message.id.asc())
    ).all()

    return [
        ChatMessage(role=message.role, content=message.content)
        for message in messages
    ]


def _get_existing_idempotent_generation(
    session: Session,
    user: User,
    conversation_id: UUID,
    key: str | None,
    message_content: str,
    model_id: UUID,
) -> Generation | None:
    if key is None:
        return None

    existing = session.scalar(
        select(Generation).where(
            Generation.user_id == user.id,
            Generation.idempotency_key == key,
        )
    )
    if existing is None:
        return None

    original_message = (
        session.get(Message, existing.user_message_id)
        if existing.user_message_id is not None
        else None
    )

    if (
        existing.conversation_id != conversation_id
        or existing.model_id != model_id
        or original_message is None
        or original_message.content != message_content
    ):
        raise ConflictError(
            "This idempotency key was already used with a different request.",
            "idempotency_key_conflict",
        )

    return existing


def _prepared_from_existing(
    session: Session,
    generation: Generation,
) -> PreparedGeneration:
    """Prepare an existing generation for persisted event replay."""

    model = session.get(Model, generation.model_id)
    if model is None:
        raise NotFoundError("Generation model not found.")

    user_message = (
        session.get(Message, generation.user_message_id)
        if generation.user_message_id is not None
        else None
    )
    if user_message is None:
        raise ConflictError(
            "The original user message is unavailable.",
            "generation_message_unavailable",
        )

    history = _load_conversation_history(
        session,
        generation.conversation_id,
        before_message_id=user_message.id,
    )
    history.append(
        ChatMessage(role="user", content=user_message.content)
    )

    last_sequence = (
        session.scalar(
            select(func.max(GenerationEvent.sequence_number)).where(
                GenerationEvent.generation_id == generation.id
            )
        )
        or 0
    )

    return PreparedGeneration(
        generation_id=generation.id,
        conversation_id=generation.conversation_id,
        model_identifier=model.model_identifier,
        adapter=None,
        messages=history,
        temperature=generation.temperature or 0.7,
        max_output_tokens=generation.max_output_tokens or 1024,
        next_sequence=last_sequence + 1,
        replay_only=True,
    )


def _create_generation_for_message(
    session: Session,
    user: User,
    conversation: Conversation,
    user_message: Message,
    model_id: UUID,
    temperature: float,
    max_output_tokens: int,
    idempotency_key: str | None,
) -> PreparedGeneration:
    model, provider, adapter = _resolve_model_and_provider(session, model_id)

    if (
        model.max_output_tokens is not None
        and max_output_tokens > model.max_output_tokens
    ):
        raise AppException(
            "Requested max_output_tokens exceeds the selected model's limit.",
            422,
            "max_output_tokens_exceeded",
        )

    active = session.scalar(
        select(Generation.id).where(
            Generation.conversation_id == conversation.id,
            Generation.status.in_(ACTIVE_STATUSES),
        )
    )
    if active is not None:
        raise ConflictError(
            "A generation is already active in this conversation.",
            "generation_already_active",
        )

    history = _load_conversation_history(
        session,
        conversation.id,
        before_message_id=user_message.id,
    )
    history.append(
        ChatMessage(role="user", content=user_message.content)
    )

    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content="",
        status="pending",
        parent_message_id=user_message.id,
    )
    session.add(assistant_message)
    session.flush()

    generation = Generation(
        user_id=user.id,
        conversation_id=conversation.id,
        provider_id=provider.id,
        model_id=model.id,
        user_message_id=user_message.id,
        assistant_message_id=assistant_message.id,
        idempotency_key=idempotency_key,
        status="queued",
        temperature=temperature,
        max_output_tokens=max_output_tokens,
        generation_parameters={
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        },
    )
    session.add(generation)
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

    now = utc_now()
    conversation.last_message_at = now
    conversation.updated_at = now

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError(
            "Another generation is already active or the idempotency key is in use.",
            "generation_conflict",
        ) from exc

    logger.info(
        "Generation queued: generation_id=%s conversation_id=%s user_id=%s",
        generation.id,
        conversation.id,
        user.id,
    )

    return PreparedGeneration(
        generation_id=generation.id,
        conversation_id=conversation.id,
        model_identifier=model.model_identifier,
        adapter=adapter,
        messages=history,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
        next_sequence=2,
    )


def prepare_generation(
    session: Session,
    user: User,
    conversation_id: UUID,
    data: GenerationRequest,
    idempotency_key: str | None = None,
) -> PreparedGeneration:
    conversation = conversation_service.get_conversation(
        session,
        user,
        conversation_id,
    )

    if conversation.status != "active":
        raise ConflictError(
            "Cannot generate a response in an archived conversation.",
            "conversation_archived",
        )

    existing = _get_existing_idempotent_generation(
        session,
        user,
        conversation_id,
        idempotency_key,
        data.message,
        data.model_id,
    )
    if existing is not None:
        return _prepared_from_existing(session, existing)

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=data.message,
        status="completed",
    )
    session.add(user_message)
    session.flush()

    try:
        return _create_generation_for_message(
            session,
            user,
            conversation,
            user_message,
            data.model_id,
            data.temperature,
            data.max_output_tokens,
            idempotency_key,
        )
    except Exception:
        session.rollback()
        raise


def prepare_retry(
    session: Session,
    user: User,
    original: Generation,
    idempotency_key: str | None = None,
) -> PreparedGeneration:
    """Create a new generation using the original generation's settings."""

    if original.status not in TERMINAL_STATUSES:
        raise ConflictError(
            "Only a completed, failed, or cancelled generation can be retried.",
            "generation_not_terminal",
        )

    conversation = conversation_service.get_conversation(
        session,
        user,
        original.conversation_id,
    )

    if conversation.status != "active":
        raise ConflictError(
            "Cannot retry a generation in an archived conversation.",
            "conversation_archived",
        )

    user_message = (
        session.get(Message, original.user_message_id)
        if original.user_message_id is not None
        else None
    )
    if user_message is None:
        raise NotFoundError("The original user message was not found.")

    if idempotency_key is not None:
        existing = session.scalar(
            select(Generation).where(
                Generation.user_id == user.id,
                Generation.idempotency_key == idempotency_key,
            )
        )

        if existing is not None:
            if (
                existing.conversation_id != original.conversation_id
                or existing.user_message_id != original.user_message_id
                or existing.model_id != original.model_id
            ):
                raise ConflictError(
                    "This idempotency key was already used for a different retry.",
                    "idempotency_key_conflict",
                )

            return _prepared_from_existing(session, existing)

    try:
        return _create_generation_for_message(
            session,
            user,
            conversation,
            user_message,
            original.model_id,
            original.temperature or 0.7,
            original.max_output_tokens or 1024,
            idempotency_key,
        )
    except Exception:
        session.rollback()
        raise


def prepare_regeneration(
    session: Session,
    user: User,
    assistant_message: Message,
) -> PreparedGeneration:
    """Create a new generation for an existing assistant response."""

    if assistant_message.role != "assistant":
        raise ConflictError(
            "Only assistant messages can be regenerated.",
            "invalid_regeneration_target",
        )

    original = session.scalar(
        select(Generation)
        .where(
            Generation.assistant_message_id == assistant_message.id,
            Generation.user_id == user.id,
        )
        .order_by(Generation.created_at.desc())
    )

    if original is None:
        raise NotFoundError("The original generation was not found.")

    if original.status not in TERMINAL_STATUSES:
        raise ConflictError(
            "The original generation is still active.",
            "generation_not_terminal",
        )

    conversation = conversation_service.get_conversation(
        session,
        user,
        assistant_message.conversation_id,
    )

    if conversation.status != "active":
        raise ConflictError(
            "Cannot regenerate a response in an archived conversation.",
            "conversation_archived",
        )

    user_message = (
        session.get(Message, original.user_message_id)
        if original.user_message_id is not None
        else None
    )
    if user_message is None:
        raise NotFoundError("The original user message was not found.")

    active_generation = session.scalar(
        select(Generation.id).where(
            Generation.conversation_id == conversation.id,
            Generation.status.in_(ACTIVE_STATUSES),
        )
    )
    if active_generation is not None:
        raise ConflictError(
            "A generation is already active in this conversation.",
            "generation_already_active",
        )

    now = utc_now()

    session.execute(
        update(Message)
        .where(
            Message.conversation_id == conversation.id,
            Message.status != "superseded",
            (
                (Message.created_at > assistant_message.created_at)
                | (
                    (Message.created_at == assistant_message.created_at)
                    & (Message.id > assistant_message.id)
                )
            ),
        )
        .values(
            status="superseded",
            updated_at=now,
        )
    )

    assistant_message.status = "superseded"
    assistant_message.updated_at = now

    try:
        return _create_generation_for_message(
            session,
            user,
            conversation,
            user_message,
            original.model_id,
            original.temperature or 0.7,
            original.max_output_tokens or 1024,
            None,
        )
    except Exception:
        session.rollback()
        raise


def append_generation_event(
    session: Session,
    generation_id: UUID,
    sequence_number: int,
    event_type: str,
    payload: dict[str, object],
) -> None:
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
) -> bool:
    generation = session.get(Generation, generation_id)
    if generation is None:
        raise NotFoundError("Generation not found.")

    if generation.status != "queued":
        return False

    if generation.cancel_requested_at is not None:
        return False

    generation.status = "running"
    generation.started_at = utc_now()
    session.commit()
    return True


def is_cancellation_requested(generation_id: UUID) -> bool:
    with SessionFactory() as session:
        generation = session.get(Generation, generation_id)

        return (
            generation is None
            or generation.status in TERMINAL_STATUSES
            or generation.cancel_requested_at is not None
        )


def update_generation_progress(
    session: Session,
    generation_id: UUID,
    content: str,
    sequence_number: int,
    delta: str,
) -> None:
    generation = session.get(Generation, generation_id)
    if generation is None or generation.assistant_message_id is None:
        raise NotFoundError("Generation assistant message not found.")

    if generation.status != "running":
        raise ConflictError("Generation is no longer running.")

    assistant = session.get(Message, generation.assistant_message_id)
    if assistant is None:
        raise NotFoundError("Assistant message not found.")

    now = utc_now()
    assistant.content = content

    if generation.first_token_at is None:
        generation.first_token_at = now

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
    generation = session.get(Generation, generation_id)
    if generation is None or generation.assistant_message_id is None:
        raise NotFoundError("Generation not found.")

    if generation.status != "running":
        raise ConflictError("Generation is no longer running.")

    assistant = session.get(Message, generation.assistant_message_id)
    if assistant is None:
        raise NotFoundError("Assistant message not found.")

    now = utc_now()

    assistant.content = content
    assistant.status = "completed"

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

    conversation = session.get(Conversation, generation.conversation_id)
    if conversation is not None:
        conversation.last_message_at = now
        conversation.updated_at = now

    session.commit()
    session.refresh(generation)
    session.refresh(assistant)

    return generation, assistant


def fail_generation(
    session: Session,
    generation_id: UUID,
    duration_ms: int,
    error_code: str,
    error_message: str,
    sequence_number: int,
) -> None:
    generation = session.get(Generation, generation_id)

    if generation is None or generation.status in TERMINAL_STATUSES:
        return

    generation.status = "failed"
    generation.completed_at = utc_now()
    generation.duration_ms = duration_ms
    generation.error_code = error_code
    generation.error_message = error_message[:2000]

    if generation.assistant_message_id is not None:
        assistant = session.get(Message, generation.assistant_message_id)
        if assistant is not None:
            assistant.status = "failed"

    append_generation_event(
        session,
        generation_id,
        sequence_number,
        "generation.failed",
        {
            "code": error_code,
            "message": error_message[:2000],
        },
    )
    session.commit()


def mark_generation_cancelled(
    session: Session,
    generation_id: UUID,
    duration_ms: int,
    sequence_number: int,
) -> None:
    generation = session.get(Generation, generation_id)

    if generation is None or generation.status in TERMINAL_STATUSES:
        return

    generation.status = "cancelled"
    generation.completed_at = utc_now()
    generation.duration_ms = duration_ms

    if generation.assistant_message_id is not None:
        assistant = session.get(Message, generation.assistant_message_id)
        if assistant is not None:
            # Keep the partial content already persisted.
            assistant.status = "failed"

    append_generation_event(
        session,
        generation_id,
        sequence_number,
        "generation.cancelled",
        {"duration_ms": duration_ms},
    )
    session.commit()


def request_generation_cancellation(
    session: Session,
    generation: Generation,
) -> None:
    if generation.status in TERMINAL_STATUSES:
        raise ConflictError(
            "This generation has already finished.",
            "generation_not_active",
        )

    if generation.cancel_requested_at is None:
        generation.cancel_requested_at = utc_now()
        session.commit()

    signal_cancellation(generation.id)


async def stream_provider_response(
    prepared: PreparedGeneration,
) -> AsyncGenerator[StreamChunk]:
    """Stream response chunks from the selected inference adapter."""

    if prepared.adapter is None:
        raise RuntimeError(
            "No inference adapter is available for this generation."
        )

    async for chunk in prepared.adapter.stream_chat(
        model=prepared.model_identifier,
        messages=prepared.messages,
        temperature=prepared.temperature,
        max_output_tokens=prepared.max_output_tokens,
    ):
        yield chunk