import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.time import utc_now
from app.db.models.message import Message
from app.db.models.user import User
from app.schemas.message import MessageCreate
from app.services.conversation_service import get_conversation

logger = logging.getLogger(__name__)


def create_message(
    session: Session,
    user: User,
    conversation_id: UUID,
    data: MessageCreate,
) -> Message:
    """Create a user message in an owned active conversation."""

    conversation = get_conversation(
        session,
        user,
        conversation_id,
    )

    if conversation.status != "active":
        raise ConflictError(
            "Cannot add messages to an archived conversation.",
            "conversation_archived",
        )

    message = Message(
        conversation_id=conversation.id,
        role="user",
        content=data.content,
    )

    now = utc_now()

    conversation.last_message_at = now
    conversation.updated_at = now

    session.add(message)
    session.commit()
    session.refresh(message)

    logger.info(
        "Message created: message_id=%s conversation_id=%s user_id=%s",
        message.id,
        conversation.id,
        user.id,
    )

    return message


def list_messages(
    session: Session,
    user: User,
    conversation_id: UUID,
    limit: int,
    offset: int,
) -> tuple[list[Message], int]:
    """Return a paginated list of messages in an owned conversation."""

    conversation = get_conversation(
        session,
        user,
        conversation_id,
    )

    total = (
        session.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == conversation.id)
        )
        or 0
    )

    messages = list(
        session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(
                Message.created_at.asc(),
                Message.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )

    return messages, total
