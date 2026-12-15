from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    application: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    status: Literal["ready"]


class LivenessResponse(BaseModel):
    status: Literal["alive"]


class InferenceHealthResponse(BaseModel):
    status: Literal["available"]
    configured_model: str
    available_models: list[str]
