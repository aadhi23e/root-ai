import logging
from collections.abc import AsyncIterator
from uuid import UUID

from openai.types.chat import ChatCompletionMessageParam
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError
from app.core.time import utc_now
from app.db.models.conversation import Conversation
from app.db.models.generation import Generation
from app.db.models.message import Message
from app.db.models.model import Model
from app.db.models.provider import Provider
from app.db.models.user import User
from app.schemas.generation import GenerationRequest
from app.services.conversation_service import get_conversation
from app.services.inference_client import (
    InferenceClient,
    get_inference_client,
)

logger = logging.getLogger(__name__)

SUPPORTED_ROLES = {"system", "user", "assistant"}

PROVIDER_ADAPTER_KEY = "openai_compatible"
PROVIDER_TYPE = "openai_compatible"
PROVIDER_NAME = "OpenAI-compatible"


class GenerationService:
    """Prepare conversation context and manage AI generation records."""

    def __init__(
        self,
        inference_client: InferenceClient | None = None,
    ) -> None:
        self._inference_client = (
            inference_client if inference_client is not None else get_inference_client()
        )

    def build_context(
        self,
        session: Session,
        user: User,
        conversation_id: UUID,
    ) -> list[ChatCompletionMessageParam]:
        """Build chronological model context from completed messages."""

        conversation = get_conversation(session, user, conversation_id)

        if conversation.status != "active":
            raise ConflictError(
                "Cannot generate responses in an archived conversation.",
                "conversation_archived",
            )

        messages = session.scalars(
            select(Message)
            .where(
                Message.conversation_id == conversation.id,
                Message.status == "completed",
                Message.role.in_(SUPPORTED_ROLES),
            )
            .order_by(Message.created_at.asc(), Message.id.asc())
        ).all()

        context: list[ChatCompletionMessageParam] = []

        for message in messages:
            if message.role == "system":
                context.append({"role": "system", "content": message.content})
            elif message.role == "user":
                context.append({"role": "user", "content": message.content})
            elif message.role == "assistant":
                context.append({"role": "assistant", "content": message.content})

        if not any(message["role"] == "user" for message in context):
            raise ConflictError(
                "A completed user message is required for generation.",
                "user_message_required",
            )

        return context

    def _get_or_create_catalog_model(
        self,
        session: Session,
    ) -> tuple[Provider, Model]:
        """Resolve the configured inference provider and model catalog entries."""

        model_identifier = get_settings().inference_model.strip()

        if not model_identifier:
            raise ConflictError(
                "No inference model is configured.",
                "inference_model_not_configured",
            )

        provider = session.scalar(
            select(Provider).where(
                Provider.adapter_key == PROVIDER_ADAPTER_KEY,
            )
        )

        if provider is None:
            provider = Provider(
                name=PROVIDER_NAME,
                provider_type=PROVIDER_TYPE,
                adapter_key=PROVIDER_ADAPTER_KEY,
                is_enabled=True,
            )
            session.add(provider)
            session.flush()

        if not provider.is_enabled:
            raise ConflictError(
                "The configured inference provider is disabled.",
                "inference_provider_disabled",
            )

        model = session.scalar(
            select(Model).where(
                Model.provider_id == provider.id,
                Model.model_identifier == model_identifier,
            )
        )

        if model is None:
            model = Model(
                provider_id=provider.id,
                model_identifier=model_identifier,
                display_name=model_identifier,
                supports_streaming=True,
                is_enabled=True,
            )
            session.add(model)
            session.flush()

        if not model.is_enabled:
            raise ConflictError(
                "The configured inference model is disabled.",
                "inference_model_disabled",
            )

        if not model.supports_streaming:
            raise ConflictError(
                "The configured inference model does not support streaming.",
                "inference_streaming_unsupported",
            )

        return provider, model

    def prepare_generation(
        self,
        session: Session,
        user: User,
        conversation_id: UUID,
        parameters: GenerationRequest,
    ) -> tuple[Generation, list[ChatCompletionMessageParam]]:
        """Validate the conversation and persist a running generation record."""

        context = self.build_context(session, user, conversation_id)

        conversation = get_conversation(session, user, conversation_id)
        provider, model = self._get_or_create_catalog_model(session)

        latest_user_message = session.scalar(
            select(Message)
            .where(
                Message.conversation_id == conversation.id,
                Message.role == "user",
                Message.status == "completed",
            )
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
        )

        if latest_user_message is None:
            raise ConflictError(
                "A completed user message is required for generation.",
                "user_message_required",
            )

        generation = Generation(
            user_id=user.id,
            conversation_id=conversation.id,
            provider_id=provider.id,
            model_id=model.id,
            user_message_id=latest_user_message.id,
            status="running",
            temperature=parameters.temperature,
            max_output_tokens=parameters.max_output_tokens,
            generation_parameters={
                "temperature": parameters.temperature,
                "max_output_tokens": parameters.max_output_tokens,
            },
            started_at=utc_now(),
        )

        try:
            session.add(generation)
            session.commit()
            session.refresh(generation)
        except Exception:
            session.rollback()
            raise

        logger.info(
            "Generation started: generation_id=%s conversation_id=%s user_id=%s",
            generation.id,
            conversation.id,
            user.id,
        )

        return generation, context

    async def stream_tokens(
        self,
        context: list[ChatCompletionMessageParam],
        parameters: GenerationRequest,
    ) -> AsyncIterator[str]:
        """Stream tokens from the configured inference provider."""

        try:
            async for token in self._inference_client.stream_chat(
                messages=context,
                temperature=parameters.temperature,
                max_tokens=parameters.max_output_tokens,
            ):
                yield token
        except Exception:
            logger.exception("Inference provider streaming failed.")
            raise

    async def stream_response(
        self,
        session: Session,
        user: User,
        conversation_id: UUID,
        parameters: GenerationRequest,
    ) -> AsyncIterator[str]:
        """Generate a response using the conversation's completed context."""

        context = self.build_context(session, user, conversation_id)

        logger.info(
            "Starting inference: conversation_id=%s user_id=%s",
            conversation_id,
            user.id,
        )

        async for token in self.stream_tokens(context, parameters):
            yield token

    def complete_generation(
        self,
        session: Session,
        generation_id: UUID,
        content: str,
        duration_ms: int,
        time_to_first_token_ms: int | None,
    ) -> tuple[Message, Generation]:
        """Persist the completed assistant message and generation atomically."""

        generation = session.get(Generation, generation_id)

        if generation is None:
            raise RuntimeError("Generation record was not found.")

        conversation = session.get(Conversation, generation.conversation_id)

        if conversation is None:
            raise RuntimeError("Generation conversation was not found.")

        if generation.status != "running":
            raise RuntimeError("Generation is no longer running.")

        now = utc_now()

        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=content,
            status="completed",
            parent_message_id=generation.user_message_id,
        )

        session.add(assistant_message)

        conversation.last_message_at = now
        conversation.updated_at = now

        generation.status = "completed"
        generation.completed_at = now
        generation.duration_ms = duration_ms
        generation.time_to_first_token_ms = time_to_first_token_ms

        try:
            session.flush()
            generation.assistant_message_id = assistant_message.id
            session.commit()
            session.refresh(assistant_message)
            session.refresh(generation)
        except Exception:
            session.rollback()
            raise

        logger.info(
            "Generation completed: generation_id=%s assistant_message_id=%s",
            generation.id,
            assistant_message.id,
        )

        return assistant_message, generation

    def fail_generation(
        self,
        session: Session,
        generation_id: UUID,
        duration_ms: int,
        error_code: str,
        error_message: str,
    ) -> None:
        """Mark a failed generation without persisting partial assistant output."""

        generation = session.get(Generation, generation_id)

        if generation is None or generation.status != "running":
            return

        generation.status = "failed"
        generation.completed_at = utc_now()
        generation.duration_ms = duration_ms
        generation.error_code = error_code
        generation.error_message = error_message[:2000]

        session.commit()

        logger.warning(
            "Generation failed: generation_id=%s error_code=%s",
            generation_id,
            error_code,
        )

    def cancel_generation(
        self,
        session: Session,
        generation_id: UUID,
        duration_ms: int,
    ) -> None:
        """Mark an interrupted generation as cancelled."""

        generation = session.get(Generation, generation_id)

        if generation is None or generation.status != "running":
            return

        generation.status = "cancelled"
        generation.completed_at = utc_now()
        generation.duration_ms = duration_ms
        generation.error_code = "generation_cancelled"
        generation.error_message = "Generation was interrupted."

        session.commit()

        logger.info("Generation cancelled: generation_id=%s", generation_id)


def get_generation_service() -> GenerationService:
    """Return a generation service using the shared inference client."""

    return GenerationService()
