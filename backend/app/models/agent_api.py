from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.models.agent import (
    AgentStatus,
    AgentStep,
)


class AgentRunRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    repository_id: str = Field(min_length=1)

    query: str = Field(
        min_length=1,
        max_length=2000,
    )

    max_steps: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    @field_validator("repository_id", "query")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be blank.")

        return value


class AgentRunResponse(BaseModel):

    repository_id: str

    query: str

    status: AgentStatus

    max_steps: int

    steps: list[AgentStep] = Field(
        default_factory=list,
    )

    final_answer: str | None = None

    error: str | None = None