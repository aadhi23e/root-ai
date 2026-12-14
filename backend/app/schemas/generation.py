from pydantic import BaseModel, ConfigDict, Field


class GenerationRequest(BaseModel):
    """Parameters controlling an AI generation request."""

    model_config = ConfigDict(extra="forbid")

    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
    )

    max_output_tokens: int = Field(
        default=1024,
        gt=0,
        le=32768,
    )
