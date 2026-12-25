from pydantic import BaseModel, Field

from app.models.context import ContextSource
from app.models.llm import LLMResponse


class RepositoryQAResponse(BaseModel):

    repository_id: str = Field(min_length=1)

    question: str = Field(min_length=1)

    answer: str = Field(min_length=1)

    sources: list[ContextSource] = Field(
        default_factory=list
    )

    llm_response: LLMResponse | None = None

    retrieved_chunks: int = Field(default=0, ge=0)

    included_chunks: int = Field(default=0, ge=0)

    skipped_chunks: int = Field(default=0, ge=0)

    context_character_count: int = Field(default=0, ge=0)