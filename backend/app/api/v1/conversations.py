from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.authentication import CurrentUser
from app.schemas.conversation import (
    ConversationCreate,
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdate,
)
from app.schemas.message import (
    MessageCreate,
    MessageListResponse,
    MessageResponse,
)
from app.services import conversation_service, message_service

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation_endpoint(
    data: ConversationCreate,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ConversationResponse:
    """Create a conversation."""

    conversation = conversation_service.create_conversation(
        session,
        current_user,
        data,
    )
    return ConversationResponse.model_validate(conversation)


@router.get(
    "",
    response_model=ConversationListResponse,
)
def list_conversations_endpoint(
    session: DatabaseSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ConversationListResponse:
    """List the authenticated user's conversations."""

    conversations, total = conversation_service.list_conversations(
        session,
        current_user,
        limit,
        offset,
    )

    return ConversationListResponse(
        items=[ConversationResponse.model_validate(item) for item in conversations],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def get_conversation_endpoint(
    conversation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ConversationResponse:
    """Retrieve a conversation."""

    return ConversationResponse.model_validate(
        conversation_service.get_conversation(
            session,
            current_user,
            conversation_id,
        )
    )


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def update_conversation_endpoint(
    conversation_id: UUID,
    data: ConversationUpdate,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ConversationResponse:
    """Update a conversation."""

    return ConversationResponse.model_validate(
        conversation_service.update_conversation(
            session,
            current_user,
            conversation_id,
            data,
        )
    )


@router.post(
    "/{conversation_id}/archive",
    response_model=ConversationResponse,
)
def archive_conversation_endpoint(
    conversation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ConversationResponse:
    """Archive a conversation."""

    return ConversationResponse.model_validate(
        conversation_service.archive_conversation(
            session,
            current_user,
            conversation_id,
        )
    )


@router.post(
    "/{conversation_id}/restore",
    response_model=ConversationResponse,
)
def restore_conversation_endpoint(
    conversation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> ConversationResponse:
    """Restore an archived conversation."""

    return ConversationResponse.model_validate(
        conversation_service.update_conversation(
            session,
            current_user,
            conversation_id,
            ConversationUpdate(status="active"),
        )
    )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation_endpoint(
    conversation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> Response:
    """Delete a conversation."""

    conversation_service.delete_conversation(
        session,
        current_user,
        conversation_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_message_endpoint(
    conversation_id: UUID,
    data: MessageCreate,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> MessageResponse:
    """Create a user message."""

    message = message_service.create_message(
        session,
        current_user,
        conversation_id,
        data,
    )
    return MessageResponse.model_validate(message)


@router.get(
    "/{conversation_id}/messages",
    response_model=MessageListResponse,
)
def list_messages_endpoint(
    conversation_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MessageListResponse:
    """List messages in a conversation."""

    messages, total = message_service.list_messages(
        session,
        current_user,
        conversation_id,
        limit,
        offset,
    )

    return MessageListResponse(
        items=[MessageResponse.model_validate(item) for item in messages],
        total=total,
        limit=limit,
        offset=offset,
    )
