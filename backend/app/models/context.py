from pydantic import BaseModel, Field


class ContextSource(BaseModel):

    source_id: str = Field(min_length=1)

    chunk_id: str = Field(min_length=1)

    file_path: str = Field(min_length=1)

    start_line: int = Field(ge=1)

    end_line: int = Field(ge=1)

    language: str

    symbol_name: str | None = None

    score: float = Field(ge=-1.0, le=1.0)


class RepositoryContext(BaseModel):

    repository_id: str = Field(min_length=1)

    context_text: str = ""

    sources: list[ContextSource] = Field(
        default_factory=list
    )

    included_chunks: int = Field(default=0, ge=0)

    skipped_chunks: int = Field(default=0, ge=0)

    character_count: int = Field(default=0, ge=0)