from collections.abc import Generator
from typing import cast

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture
def client() -> Generator[TestClient]:
    """Create an isolated API client and SQLite database."""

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

    def override_get_db() -> Generator[Session]:
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def authenticate(
    client: TestClient,
    email: str = "test@example.com",
) -> dict[str, str]:
    """Register a user and return authenticated request headers."""

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123",
            "display_name": "Test User",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "StrongPassword123",
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def create_conversation(
    client: TestClient,
    headers: dict[str, str],
    title: str = "Test conversation",
) -> dict[str, object]:
    """Create a conversation and return its response data."""

    response = client.post(
        "/api/v1/conversations",
        json={"title": title},
        headers=headers,
    )

    assert response.status_code == 201
    return cast(dict[str, object], response.json())


def test_create_conversation(client: TestClient) -> None:
    headers = authenticate(client)

    response = client.post(
        "/api/v1/conversations",
        json={"title": "Learning Python"},
        headers=headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Learning Python"
    assert data["status"] == "active"
    assert data["id"] is not None


def test_create_conversation_uses_default_title(
    client: TestClient,
) -> None:
    headers = authenticate(client)

    response = client.post(
        "/api/v1/conversations",
        json={},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["title"] == "New conversation"


def test_create_conversation_rejects_empty_title(
    client: TestClient,
) -> None:
    headers = authenticate(client)

    response = client.post(
        "/api/v1/conversations",
        json={"title": "   "},
        headers=headers,
    )

    assert response.status_code == 422


def test_create_conversation_requires_authentication(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/conversations",
        json={"title": "Unauthorized"},
    )

    assert response.status_code == 401


def test_list_conversations(client: TestClient) -> None:
    headers = authenticate(client)

    create_conversation(client, headers, "First")
    create_conversation(client, headers, "Second")

    response = client.get(
        "/api/v1/conversations",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2


def test_conversation_pagination(client: TestClient) -> None:
    headers = authenticate(client)

    for index in range(3):
        create_conversation(client, headers, f"Conversation {index}")

    response = client.get(
        "/api/v1/conversations?limit=2&offset=0",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2

    response = client.get(
        "/api/v1/conversations?limit=2&offset=2",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_get_conversation(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.get(
        f"/api/v1/conversations/{conversation['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == conversation["id"]


def test_update_conversation_title(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.patch(
        f"/api/v1/conversations/{conversation['id']}",
        json={"title": "Updated title"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"


def test_update_conversation_rejects_empty_update(
    client: TestClient,
) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.patch(
        f"/api/v1/conversations/{conversation['id']}",
        json={},
        headers=headers,
    )

    assert response.status_code == 422


def test_archive_and_restore_conversation(
    client: TestClient,
) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    archive = client.post(
        f"/api/v1/conversations/{conversation['id']}/archive",
        headers=headers,
    )

    assert archive.status_code == 200
    assert archive.json()["status"] == "archived"

    restore = client.post(
        f"/api/v1/conversations/{conversation['id']}/restore",
        headers=headers,
    )

    assert restore.status_code == 200
    assert restore.json()["status"] == "active"


def test_delete_conversation(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.delete(
        f"/api/v1/conversations/{conversation['id']}",
        headers=headers,
    )

    assert response.status_code == 204

    get_response = client.get(
        f"/api/v1/conversations/{conversation['id']}",
        headers=headers,
    )

    assert get_response.status_code == 404


def test_user_cannot_access_another_users_conversation(
    client: TestClient,
) -> None:
    first_headers = authenticate(client, "first@example.com")
    second_headers = authenticate(client, "second@example.com")

    conversation = create_conversation(
        client,
        first_headers,
        "Private conversation",
    )

    response = client.get(
        f"/api/v1/conversations/{conversation['id']}",
        headers=second_headers,
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_conversation(
    client: TestClient,
) -> None:
    first_headers = authenticate(client, "first@example.com")
    second_headers = authenticate(client, "second@example.com")

    conversation = create_conversation(
        client,
        first_headers,
    )

    response = client.patch(
        f"/api/v1/conversations/{conversation['id']}",
        json={"title": "Unauthorized update"},
        headers=second_headers,
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_conversation(
    client: TestClient,
) -> None:
    first_headers = authenticate(client, "first@example.com")
    second_headers = authenticate(client, "second@example.com")

    conversation = create_conversation(
        client,
        first_headers,
    )

    response = client.delete(
        f"/api/v1/conversations/{conversation['id']}",
        headers=second_headers,
    )

    assert response.status_code == 404


def test_create_user_message(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "Hello Root AI"},
        headers=headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["role"] == "user"
    assert data["content"] == "Hello Root AI"
    assert data["conversation_id"] == conversation["id"]


def test_message_content_is_normalized(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "  Hello  "},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["content"] == "Hello"


def test_empty_message_is_rejected(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "   "},
        headers=headers,
    )

    assert response.status_code == 422


# def test_list_messages(client: TestClient) -> None:
#     headers = authenticate(client)
#     conversation = create_conversation(client, headers)

#     for content in ("First message", "Second message", "Third message"):
#         response = client.post(
#             f"/api/v1/conversations/{conversation['id']}/messages",
#             json={"content": content},
#             headers=headers,
#         )
#         assert response.status_code == 201

#     response = client.get(
#         f"/api/v1/conversations/{conversation['id']}/messages",
#         headers=headers,
#     )

#     assert response.status_code == 200

#     data = response.json()

#     assert data["total"] == 3
#     assert len(data["items"]) == 3
#     assert [item["content"] for item in data["items"]] == [
#         "First message",
#         "Second message",
#         "Third message",
#     ]


def test_message_pagination(client: TestClient) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    for index in range(3):
        client.post(
            f"/api/v1/conversations/{conversation['id']}/messages",
            json={"content": f"Message {index}"},
            headers=headers,
        )

    response = client.get(
        f"/api/v1/conversations/{conversation['id']}/messages?limit=2&offset=1",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2


def test_message_updates_conversation_timestamps(
    client: TestClient,
) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "Update timestamps"},
        headers=headers,
    )

    assert response.status_code == 201

    updated = client.get(
        f"/api/v1/conversations/{conversation['id']}",
        headers=headers,
    )

    assert updated.status_code == 200
    assert updated.json()["last_message_at"] is not None


def test_archived_conversation_rejects_new_messages(
    client: TestClient,
) -> None:
    headers = authenticate(client)
    conversation = create_conversation(client, headers)

    client.post(
        f"/api/v1/conversations/{conversation['id']}/archive",
        headers=headers,
    )

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "This should fail"},
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conversation_archived"


def test_user_cannot_add_message_to_another_users_conversation(
    client: TestClient,
) -> None:
    first_headers = authenticate(client, "first@example.com")
    second_headers = authenticate(client, "second@example.com")

    conversation = create_conversation(client, first_headers)

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "Unauthorized message"},
        headers=second_headers,
    )

    assert response.status_code == 404


def test_user_cannot_list_another_users_messages(
    client: TestClient,
) -> None:
    first_headers = authenticate(client, "first@example.com")
    second_headers = authenticate(client, "second@example.com")

    conversation = create_conversation(client, first_headers)

    response = client.get(
        f"/api/v1/conversations/{conversation['id']}/messages",
        headers=second_headers,
    )

    assert response.status_code == 404
