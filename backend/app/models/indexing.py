from pydantic import BaseModel, Field


class RepositoryIndexingResult(BaseModel):

    repository_id: str = Field(min_length=1)

    indexed_chunks: int = Field(default=0, ge=0)

    provider: str = Field(min_length=1)

    model_name: str = Field(min_length=1)

    dimensions: int = Field(default=0, ge=0)

    indexing_time_seconds: float = Field(
        default=0.0,
        ge=0,
    )