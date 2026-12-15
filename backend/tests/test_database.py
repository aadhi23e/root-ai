import uuid
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Conversation, Generation, Message, Model, Provider, User


@pytest.fixture
def db_session() -> Generator[Session]:
    """Create an isolated in-memory SQLite database for a test."""

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(
        dbapi_connection: object,
        _: object,
    ) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(test_engine)

    try:
        with Session(test_engine) as session:
            yield session
    finally:
        test_engine.dispose()


def create_user(session: Session) -> User:
    """Create and persist a test user."""

    user = User(
        email="user@example.com",
        password_hash="test-password-hash",
        display_name="Test User",
    )
    session.add(user)
    session.flush()
    return user


def test_user_can_own_multiple_conversations(
    db_session: Session,
) -> None:
    user = create_user(db_session)

    first = Conversation(user_id=user.id, title="First conversation")
    second = Conversation(user_id=user.id, title="Second conversation")

    db_session.add_all([first, second])
    db_session.commit()

    assert len(user.conversations) == 2
    assert first.user_id == user.id
    assert second.user_id == user.id


def test_conversation_can_contain_multiple_messages(
    db_session: Session,
) -> None:
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    db_session.add(conversation)
    db_session.flush()

    first = Message(
        conversation_id=conversation.id,
        role="user",
        content="Hello",
    )
    second = Message(
        conversation_id=conversation.id,
        role="assistant",
        content="Hello! How can I help?",
    )

    db_session.add_all([first, second])
    db_session.commit()

    assert len(conversation.messages) == 2
    assert {message.role for message in conversation.messages} == {
        "user",
        "assistant",
    }


def test_provider_can_have_multiple_models(
    db_session: Session,
) -> None:
    provider = Provider(
        name="Test Provider",
        provider_type="local",
        adapter_key="test-provider",
    )

    db_session.add(provider)
    db_session.flush()

    first = Model(
        provider_id=provider.id,
        model_identifier="model-a",
        display_name="Model A",
    )
    second = Model(
        provider_id=provider.id,
        model_identifier="model-b",
        display_name="Model B",
    )

    db_session.add_all([first, second])
    db_session.commit()

    assert len(provider.models) == 2


def test_generation_references_correct_entities(
    db_session: Session,
) -> None:
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    provider = Provider(
        name="Test Provider",
        provider_type="local",
        adapter_key="test-provider",
    )

    db_session.add_all([conversation, provider])
    db_session.flush()

    model = Model(
        provider_id=provider.id,
        model_identifier="test-model",
        display_name="Test Model",
    )

    db_session.add(model)
    db_session.flush()

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content="Explain SQLAlchemy.",
    )

    db_session.add(user_message)
    db_session.flush()

    generation = Generation(
        user_id=user.id,
        conversation_id=conversation.id,
        provider_id=provider.id,
        model_id=model.id,
        user_message_id=user_message.id,
        status="completed",
        duration_ms=1200,
    )

    db_session.add(generation)
    db_session.commit()

    assert generation.user.id == user.id
    assert generation.conversation.id == conversation.id
    assert generation.provider.id == provider.id
    assert generation.model.id == model.id


def test_duplicate_user_email_is_rejected(
    db_session: Session,
) -> None:
    create_user(db_session)
    db_session.commit()

    duplicate = User(
        email="user@example.com",
        password_hash="another-hash",
        display_name="Another User",
    )

    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_invalid_message_role_is_rejected(
    db_session: Session,
) -> None:
    user = create_user(db_session)

    conversation = Conversation(user_id=user.id)
    db_session.add(conversation)
    db_session.flush()

    invalid_message = Message(
        conversation_id=conversation.id,
        role="invalid-role",
        content="This should fail.",
    )

    db_session.add(invalid_message)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_invalid_conversation_foreign_key_is_rejected(
    db_session: Session,
) -> None:
    invalid_conversation = Conversation(
        user_id=uuid.uuid4(),
        title="Invalid conversation",
    )

    db_session.add(invalid_conversation)

    with pytest.raises(IntegrityError):
        db_session.commit()
