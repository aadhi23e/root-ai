from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app

TEST_JWT_SECRET = (
    "root-ai-test-secret-key-2026-"
    "27810e155839550914a7b86a39c38b28"
    "1a10959603acfb4feedf21017816e6b9"
)


@pytest.fixture
def auth_client() -> Generator[TestClient]:
    """Create an API client with an isolated SQLite database."""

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


def register_payload() -> dict[str, str]:
    """Return a valid registration payload."""

    return {
        "email": "test@example.com",
        "password": "StrongPassword123",
        "display_name": "Test User",
    }


def test_register_user(auth_client: TestClient) -> None:
    response = auth_client.post(
        "/api/v1/auth/register",
        json=register_payload(),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "test@example.com"
    assert data["display_name"] == "Test User"
    assert data["is_active"] is True
    assert "password_hash" not in data


def test_register_normalizes_email(auth_client: TestClient) -> None:
    payload = register_payload()
    payload["email"] = " TEST@EXAMPLE.COM "

    response = auth_client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"


def test_register_rejects_duplicate_email(
    auth_client: TestClient,
) -> None:
    payload = register_payload()

    first = auth_client.post("/api/v1/auth/register", json=payload)
    second = auth_client.post("/api/v1/auth/register", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "email_already_registered"


@pytest.mark.parametrize(
    "password",
    [
        "short",
        "alllowercasepassword",
        "ALLUPPERCASEPASSWORD",
        "NoNumbersHere",
    ],
)
def test_register_rejects_weak_password(
    auth_client: TestClient,
    password: str,
) -> None:
    payload = register_payload()
    payload["password"] = password

    response = auth_client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert response.status_code == 422


def test_register_rejects_invalid_email(
    auth_client: TestClient,
) -> None:
    payload = register_payload()
    payload["email"] = "not-an-email"

    response = auth_client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert response.status_code == 422


def test_login_returns_access_token(auth_client: TestClient) -> None:
    auth_client.post(
        "/api/v1/auth/register",
        json=register_payload(),
    )

    response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert data["expires_in"] > 0


def test_login_rejects_incorrect_password(
    auth_client: TestClient,
) -> None:
    auth_client.post(
        "/api/v1/auth/register",
        json=register_payload(),
    )

    response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "IncorrectPassword123",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_failed"


def test_login_rejects_unknown_email(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 401


def test_me_returns_authenticated_user(
    auth_client: TestClient,
) -> None:
    auth_client.post(
        "/api/v1/auth/register",
        json=register_payload(),
    )

    login_response = auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "StrongPassword123",
        },
    )

    token = login_response.json()["access_token"]

    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_me_rejects_missing_token(auth_client: TestClient) -> None:
    response = auth_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(auth_client: TestClient) -> None:
    response = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
