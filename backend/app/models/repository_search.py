from pydantic import BaseModel, Field


class RepositorySearchResult(BaseModel):

    chunk_id: str

    file_path: str

    language: str | None = None

    chunk_type: str | None = None

    symbol_name: str | None = None

    parent_symbol: str | None = None

    start_line: int | None = None

    end_line: int | None = None

    content: str

    score: float = Field(
        ge=-1.0,
        le=1.0,
    )