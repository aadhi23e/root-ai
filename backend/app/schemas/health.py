from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    status: Literal["ok"]
    application: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    status: Literal["ready"]


class LivenessResponse(BaseModel):
    status: Literal["alive"]


class ProviderHealthItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    healthy: bool
    model_count: int = 0
    error: str | None = None
    available_models: list[str] = []


class InferenceHealthResponse(BaseModel):
    status: Literal["available", "degraded", "unavailable"]
    providers: list[ProviderHealthItem]