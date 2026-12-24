from pydantic import BaseModel, Field, model_validator


class CodeChunk(BaseModel):

    chunk_id: str = Field(min_length=1)

    repository: str | None = None
    branch: str | None = None

    file_path: str = Field(min_length=1)
    language: str
    file_type: str

    chunk_type: str

    symbol_name: str | None = None
    parent_symbol: str | None = None

    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)

    content: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_line_range(self):

        if self.end_line < self.start_line:
            raise ValueError(
                "end_line must be greater than or equal to start_line."
            )

        return self