from pydantic import BaseModel, Field

class LLMResponse(BaseModel):

    content: str = Field(min_length=1)

    provider: str = Field(min_length=1)

    model_name: str = Field(min_length=1)

    input_tokens: int | None = Field(
        default=None,
        ge=0,
    )

    output_tokens: int | None = Field(
        default=None,
        ge=0,
    )

    latency_seconds: float = Field(
        default=0.0,
        ge=0,
        allow_inf_nan=False,
    )