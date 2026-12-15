import logging
from uuid import UUID

from sqlalchemy import case, func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.time import utc_now
from app.db.models.conversation import Conversation
from app.db.models.generation import Generation
from app.db.models.message import Message
from app.db.models.user import User
from app.schemas.message import MessageCreate, MessageUpdate
from app.services.conversation_service import get_conversation

logger = logging.getLogger(__name__)


def create_message(
    session: Session,
    user: User,
    conversation_id: UUID,
    data: MessageCreate,
) -> Message:
    conversation = get_conversation(session, user, conversation_id)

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
    conversation = get_conversation(session, user, conversation_id)

    filters = [Message.conversation_id == conversation.id]

    total = (
        session.scalar(select(func.count()).select_from(Message).where(*filters)) or 0
    )

    messages = list(
        session.scalars(
            select(Message)
            .where(*filters)
            .order_by(
                Message.created_at.asc(),
                case(
                    (Message.role == "user", 0),
                    (Message.role == "assistant", 1),
                    else_=2,
                ),
                Message.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )

    return messages, total


def edit_message(
    session: Session,
    user: User,
    message_id: UUID,
    data: MessageUpdate,
) -> Message:
    """Edit a user message and supersede all later conversation messages."""

    message = session.scalar(
        select(Message)
        .join(Conversation)
        .where(
            Message.id == message_id,
            Conversation.user_id == user.id,
        )
    )

    if message is None:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("Message not found.")

    if message.role != "user":
        raise ConflictError(
            "Only user messages can be edited.",
            "message_not_editable",
        )

    if message.status != "completed":
        raise ConflictError(
            "Only completed messages can be edited.",
            "message_not_editable",
        )

    conversation = session.get(Conversation, message.conversation_id)
    if conversation is None:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("Conversation not found.")

    if conversation.status != "active":
        raise ConflictError(
            "Cannot edit messages in an archived conversation.",
            "conversation_archived",
        )

    active_generation = session.scalar(
        select(Generation.id).where(
            Generation.conversation_id == conversation.id,
            Generation.status.in_(["queued", "running"]),
        )
    )
    if active_generation is not None:
        raise ConflictError(
            "Cancel the active generation before editing a message.",
            "generation_already_active",
        )

    now = utc_now()

    # Supersede all messages after the edited message.
    session.execute(
        update(Message)
        .where(
            Message.conversation_id == conversation.id,
            Message.status != "superseded",
            (
                (Message.created_at > message.created_at)
                | (
                    (Message.created_at == message.created_at)
                    & (Message.id > message.id)
                )
            ),
        )
        .values(status="superseded", updated_at=now)
    )

    message.content = data.content
    message.edited_at = now
    message.updated_at = now

    conversation.last_message_at = now
    conversation.updated_at = now

    session.commit()
    session.refresh(message)

    logger.info(
        "Message edited: message_id=%s conversation_id=%s user_id=%s",
        message.id,
        conversation.id,
        user.id,
    )

    return message
