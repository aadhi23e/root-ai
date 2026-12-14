import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.models.conversation import Conversation
from app.db.models.user import User
from app.schemas.conversation import ConversationCreate, ConversationUpdate

logger = logging.getLogger(__name__)


def create_conversation(
    session: Session,
    user: User,
    data: ConversationCreate,
) -> Conversation:
    """Create a conversation owned by the authenticated user."""

    conversation = Conversation(
        user_id=user.id,
        title=data.title,
    )

    session.add(conversation)
    session.commit()
    session.refresh(conversation)

    logger.info(
        "Conversation created: conversation_id=%s user_id=%s",
        conversation.id,
        user.id,
    )

    return conversation


def list_conversations(
    session: Session,
    user: User,
    limit: int,
    offset: int,
) -> tuple[list[Conversation], int]:
    """Return a paginated list of the user's conversations."""

    filters = [Conversation.user_id == user.id]

    total = (
        session.scalar(select(func.count()).select_from(Conversation).where(*filters))
        or 0
    )

    conversations = list(
        session.scalars(
            select(Conversation)
            .where(*filters)
            .order_by(
                Conversation.updated_at.desc(),
                Conversation.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )

    return conversations, total


def get_conversation(
    session: Session,
    user: User,
    conversation_id: UUID,
) -> Conversation:
    """Retrieve a conversation owned by the user."""

    conversation = session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id,
        )
    )

    if conversation is None:
        raise NotFoundError("Conversation not found.")

    return conversation


def update_conversation(
    session: Session,
    user: User,
    conversation_id: UUID,
    data: ConversationUpdate,
) -> Conversation:
    """Update a conversation's title or status."""

    conversation = get_conversation(
        session,
        user,
        conversation_id,
    )

    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(conversation, field, value)

    session.commit()
    session.refresh(conversation)

    logger.info(
        "Conversation updated: conversation_id=%s user_id=%s",
        conversation.id,
        user.id,
    )

    return conversation


def archive_conversation(
    session: Session,
    user: User,
    conversation_id: UUID,
) -> Conversation:
    """Archive a conversation."""

    conversation = get_conversation(
        session,
        user,
        conversation_id,
    )

    conversation.status = "archived"

    session.commit()
    session.refresh(conversation)

    return conversation


def delete_conversation(
    session: Session,
    user: User,
    conversation_id: UUID,
) -> None:
    """Permanently delete a conversation."""

    conversation = get_conversation(
        session,
        user,
        conversation_id,
    )

    session.delete(conversation)
    session.commit()

    logger.info(
        "Conversation deleted: conversation_id=%s user_id=%s",
        conversation_id,
        user.id,
    )
