import asyncio
from collections.abc import AsyncIterator, Generator
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.exceptions import ConflictError, NotFoundError
from app.db.base import Base
from app.db.models.conversation import Conversation
from app.db.models.message import Message
from app.db.models.user import User
from app.schemas.generation import GenerationRequest
from app.services.generation_service import GenerationService
from app.services.inference_client import (
    InferenceClient,
    InferenceProviderError,
)


@pytest.fixture
def db_session() -> Generator[Session]:
    """Create an isolated in-memory database."""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection: object,
        _: object,
    ) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    try:
        with Session(engine) as session:
            yield session
    finally:
        engine.dispose()


def create_user_and_conversation(
    session: Session,
) -> tuple[User, Conversation]:
    """Create a user and an owned conversation."""

    user = User(
        email="generation@example.com",
        password_hash="test-password-hash",
        display_name="Generation User",
    )

    session.add(user)
    session.flush()

    conversation = Conversation(
        user_id=user.id,
        title="Generation test",
    )

    session.add(conversation)
    session.commit()

    return user, conversation


def add_message(
    session: Session,
    conversation_id: UUID,
    role: str,
    content: str,
    status: str = "completed",
    created_at: datetime | None = None,
) -> Message:
    """Create a message for context tests."""

    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        status=status,
        created_at=created_at,
    )

    session.add(message)
    session.flush()

    return message


def test_build_context_preserves_message_order(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    timestamp = datetime(2026, 1, 1, tzinfo=UTC)

    add_message(
        db_session,
        conversation.id,
        "system",
        "You are a helpful assistant.",
        created_at=timestamp,
    )

    add_message(
        db_session,
        conversation.id,
        "user",
        "Hello",
        created_at=timestamp + timedelta(seconds=1),
    )

    add_message(
        db_session,
        conversation.id,
        "assistant",
        "Hello! How can I help?",
        created_at=timestamp + timedelta(seconds=2),
    )

    service = GenerationService()

    context = service.build_context(
        db_session,
        user,
        conversation.id,
    )

    assert context == [
        {
            "role": "system",
            "content": "You are a helpful assistant.",
        },
        {
            "role": "user",
            "content": "Hello",
        },
        {
            "role": "assistant",
            "content": "Hello! How can I help?",
        },
    ]


def test_build_context_excludes_failed_messages(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    timestamp = datetime(2026, 1, 1, tzinfo=UTC)

    add_message(
        db_session,
        conversation.id,
        "user",
        "Hello",
        created_at=timestamp,
    )

    add_message(
        db_session,
        conversation.id,
        "assistant",
        "Failed response",
        status="failed",
        created_at=timestamp + timedelta(seconds=1),
    )

    context = GenerationService().build_context(
        db_session,
        user,
        conversation.id,
    )

    assert len(context) == 1
    assert context[0]["content"] == "Hello"


def test_build_context_excludes_unsupported_roles(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    add_message(
        db_session,
        conversation.id,
        "user",
        "Hello",
    )

    add_message(
        db_session,
        conversation.id,
        "tool",
        "Tool result",
    )

    context = GenerationService().build_context(
        db_session,
        user,
        conversation.id,
    )

    assert len(context) == 1
    assert context[0]["role"] == "user"


def test_build_context_rejects_archived_conversation(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    conversation.status = "archived"
    db_session.commit()

    with pytest.raises(ConflictError):
        GenerationService().build_context(
            db_session,
            user,
            conversation.id,
        )


def test_build_context_enforces_conversation_ownership(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    another_user = User(
        email="another@example.com",
        password_hash="test-password-hash",
        display_name="Another User",
    )

    db_session.add(another_user)
    db_session.commit()

    with pytest.raises(NotFoundError):
        GenerationService().build_context(
            db_session,
            another_user,
            conversation.id,
        )


def test_build_context_requires_user_message(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    add_message(
        db_session,
        conversation.id,
        "assistant",
        "Previous response",
    )

    with pytest.raises(ConflictError) as exc_info:
        GenerationService().build_context(
            db_session,
            user,
            conversation.id,
        )

    assert exc_info.value.error_code == "user_message_required"


class FakeInferenceClient:
    """Fake inference client for service tests."""

    def __init__(self) -> None:
        self.received_messages: list[object] | None = None
        self.received_temperature: float | None = None
        self.received_max_tokens: int | None = None

    async def _generate(self) -> AsyncIterator[str]:
        yield "Hello"
        yield " from"
        yield " Root AI"

    def stream_chat(
        self,
        messages: list[object],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        self.received_messages = messages
        self.received_temperature = temperature
        self.received_max_tokens = max_tokens

        return self._generate()


def test_stream_response_uses_generation_parameters(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    add_message(
        db_session,
        conversation.id,
        "user",
        "Say hello",
    )

    fake_client = FakeInferenceClient()

    service = GenerationService(cast(InferenceClient, fake_client))

    parameters = GenerationRequest(
        temperature=0.3,
        max_output_tokens=512,
    )

    async def collect_tokens() -> list[str]:
        return [
            token
            async for token in service.stream_response(
                db_session,
                user,
                conversation.id,
                parameters,
            )
        ]

    tokens = asyncio.run(collect_tokens())

    assert tokens == ["Hello", " from", " Root AI"]
    assert fake_client.received_temperature == 0.3
    assert fake_client.received_max_tokens == 512
    assert fake_client.received_messages is not None


class FailingInferenceClient:
    """Fake inference client that raises a provider error."""

    async def _generate(self) -> AsyncIterator[str]:
        raise InferenceProviderError("Provider unavailable")
        yield ""

    def stream_chat(
        self,
        messages: list[object],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        return self._generate()


def test_stream_response_propagates_provider_errors(
    db_session: Session,
) -> None:
    user, conversation = create_user_and_conversation(db_session)

    add_message(
        db_session,
        conversation.id,
        "user",
        "Hello",
    )

    service = GenerationService(cast(InferenceClient, FailingInferenceClient()))

    async def collect_tokens() -> None:
        async for _ in service.stream_response(
            db_session,
            user,
            conversation.id,
            GenerationRequest(),
        ):
            pass

    with pytest.raises(InferenceProviderError):
        asyncio.run(collect_tokens())
