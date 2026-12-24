from pydantic import BaseModel, Field

from app.models.embedding import ChunkEmbedding


class VectorSearchResult(BaseModel):

    embedding: ChunkEmbedding

    score: float = Field(
        ge=-1.0,
        le=1.0,
        allow_inf_nan=False,
    )