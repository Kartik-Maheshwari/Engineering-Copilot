from pydantic import BaseModel, Field


class RAGPrompt(BaseModel):

    system_instruction: str = Field(min_length=1)

    user_message: str = Field(min_length=1)

    repository_id: str = Field(min_length=1)

    source_ids: list[str] = Field(
        default_factory=list
    )