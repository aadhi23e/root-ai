from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.v1.generations import stream_generation_response
from app.db.session import get_db
from app.dependencies.authentication import CurrentUser
from app.schemas.message import MessageResponse, MessageUpdate
from app.services import generation_engine, message_service

router = APIRouter(
    prefix="/messages",
    tags=["Messages"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.patch(
    "/{message_id}",
    response_model=MessageResponse,
)
def edit_message_endpoint(
    message_id: UUID,
    data: MessageUpdate,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> MessageResponse:
    message = message_service.edit_message(
        session,
        current_user,
        message_id,
        data,
    )
    return MessageResponse.model_validate(message)


@router.post(
    "/{message_id}/regenerate",
)
def regenerate_message_endpoint(
    message_id: UUID,
    session: DatabaseSession,
    current_user: CurrentUser,
) -> StreamingResponse:
    message = generation_engine.get_owned_message(
        session,
        current_user,
        message_id,
    )

    prepared = generation_engine.prepare_regeneration(
        session,
        current_user,
        message,
    )

    return stream_generation_response(
        prepared,
        current_user.id,
    )
