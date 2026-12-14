import logging
from collections.abc import AsyncIterator
from uuid import UUID

from openai.types.chat import ChatCompletionMessageParam
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.db.models.message import Message
from app.db.models.user import User
from app.schemas.generation import GenerationRequest
from app.services.conversation_service import get_conversation
from app.services.inference_client import (
    InferenceClient,
    get_inference_client,
)

logger = logging.getLogger(__name__)

SUPPORTED_ROLES = {"system", "user", "assistant"}


class GenerationService:
    """Prepare conversation context and generate AI responses."""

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

        conversation = get_conversation(
            session,
            user,
            conversation_id,
        )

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
            .order_by(
                Message.created_at.asc(),
                Message.id.asc(),
            )
        ).all()

        context: list[ChatCompletionMessageParam] = []

        for message in messages:
            if message.role == "system":
                context.append(
                    {
                        "role": "system",
                        "content": message.content,
                    }
                )

            elif message.role == "user":
                context.append(
                    {
                        "role": "user",
                        "content": message.content,
                    }
                )

            elif message.role == "assistant":
                context.append(
                    {
                        "role": "assistant",
                        "content": message.content,
                    }
                )

        if not any(message["role"] == "user" for message in context):
            raise ConflictError(
                "A completed user message is required for generation.",
                "user_message_required",
            )

        return context

    async def stream_response(
        self,
        session: Session,
        user: User,
        conversation_id: UUID,
        parameters: GenerationRequest,
    ) -> AsyncIterator[str]:
        """Generate a response using the conversation's completed context."""

        context = self.build_context(
            session,
            user,
            conversation_id,
        )

        logger.info(
            "Starting inference: conversation_id=%s user_id=%s",
            conversation_id,
            user.id,
        )

        try:
            async for token in self._inference_client.stream_chat(
                messages=context,
                temperature=parameters.temperature,
                max_tokens=parameters.max_output_tokens,
            ):
                yield token

        except Exception:
            logger.exception(
                "Generation failed: conversation_id=%s user_id=%s",
                conversation_id,
                user.id,
            )
            raise


def get_generation_service() -> GenerationService:
    """Return a generation service using the shared inference client."""

    return GenerationService()
