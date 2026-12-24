from math import isfinite

from pydantic import BaseModel, Field, field_validator, model_validator


class ChunkEmbedding(BaseModel):

    chunk_id: str = Field(min_length=1)

    repository: str | None = None
    branch: str | None = None

    file_path: str = Field(min_length=1)

    provider: str = Field(min_length=1)
    model_name: str = Field(min_length=1)

    dimensions: int = Field(ge=1)

    vector: list[float] = Field(min_length=1)

    @field_validator("vector")
    @classmethod
    def validate_vector(cls, value):

        if not all(isfinite(number) for number in value):
            raise ValueError(
                "Embedding vector must contain only finite values."
            )

        return value

    @model_validator(mode="after")
    def validate_dimensions(self):

        if len(self.vector) != self.dimensions:
            raise ValueError(
                "Embedding dimensions must match vector length."
            )

        return self