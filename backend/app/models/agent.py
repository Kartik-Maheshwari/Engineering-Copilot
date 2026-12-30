from enum import Enum
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class AgentStatus(str, Enum):

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    MAX_STEPS_REACHED = "max_steps_reached"


class AgentActionType(str, Enum):

    TOOL_CALL = "tool_call"
    FINAL_ANSWER = "final_answer"

class AnswerType(str, Enum):

    REPOSITORY = "repository"
    GENERAL = "general"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class AgentAction(BaseModel):

    model_config = ConfigDict(extra="forbid")

    action_type: AgentActionType

    tool_name: str | None = None

    arguments: dict[str, Any] = Field(
        default_factory=dict,
    )

    final_answer: str | None = None

    answer_type: AnswerType | None = None

    @model_validator(mode="after")
    def validate_action(self):

        if self.action_type == AgentActionType.TOOL_CALL:

            if not self.tool_name or not self.tool_name.strip():
                raise ValueError(
                    "Tool name is required for a tool call."
                )

            if self.final_answer is not None:
                raise ValueError(
                    "Tool calls cannot contain a final answer."
                )

        elif self.action_type == AgentActionType.FINAL_ANSWER:

            if not self.final_answer or not self.final_answer.strip():
                raise ValueError(
                    "Final answer is required."
                )

            if self.tool_name is not None or self.arguments:
                raise ValueError(
                    "Final answers cannot contain tool calls."
                )

        return self


class AgentObservation(BaseModel):

    tool_name: str

    arguments: dict[str, Any] = Field(
        default_factory=dict,
    )

    result: Any = None

    error: str | None = None

    success: bool = True


class AgentStep(BaseModel):

    step_number: int = Field(ge=1)

    action: AgentAction

    observation: AgentObservation | None = None


class AgentState(BaseModel):

    repository_id: str = Field(min_length=1)

    query: str = Field(min_length=1, max_length=2000)

    status: AgentStatus = AgentStatus.PENDING

    max_steps: int = Field(default=5, ge=1, le=10)

    steps: list[AgentStep] = Field(
        default_factory=list,
    )

    final_answer: str | None = None

    error: str | None = None