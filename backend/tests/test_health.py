from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import app.api.v1.health as health
from app.core.config import settings
from app.main import app
from app.services.inference_client import InferenceProviderError

client = TestClient(app)


def test_root_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "application": "Root AI API",
        "version": "0.0.1",
        "status": "running",
        "docs": "/docs",
    }


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"
    assert data["application"] == "Root AI API"
    assert data["version"] == "0.0.1"


def test_readiness_endpoint() -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_liveness_endpoint() -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_inference_health_endpoint_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_client = SimpleNamespace(
        check_connection=AsyncMock(
            return_value=[settings.inference_model, "another-model"]
        )
    )

    monkeypatch.setattr(
        health,
        "get_inference_client",
        lambda: mock_client,
    )

    response = client.get("/api/v1/health/inference")

    assert response.status_code == 200
    assert response.json() == {
        "status": "available",
        "configured_model": settings.inference_model,
        "available_models": [
            settings.inference_model,
            "another-model",
        ],
    }

    mock_client.check_connection.assert_awaited_once()


def test_inference_health_endpoint_provider_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_client = SimpleNamespace(
        check_connection=AsyncMock(
            side_effect=InferenceProviderError("Connection failed")
        )
    )

    monkeypatch.setattr(
        health,
        "get_inference_client",
        lambda: mock_client,
    )

    response = client.get("/api/v1/health/inference")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "http_error"
    assert response.json()["error"]["message"] == ("Inference provider is unavailable.")


def test_inference_health_endpoint_configured_model_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_client = SimpleNamespace(
        check_connection=AsyncMock(return_value=["another-model", "some-other-model"])
    )

    monkeypatch.setattr(
        health,
        "get_inference_client",
        lambda: mock_client,
    )

    response = client.get("/api/v1/health/inference")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "http_error"
    assert response.json()["error"]["message"] == (
        "Configured inference model is not available."
    )


def test_cors_preflight() -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ("http://localhost:5173")
