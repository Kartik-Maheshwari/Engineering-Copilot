from pydantic import BaseModel, Field, field_validator

class RepositoryCreateRequest(BaseModel):

    repo_url: str = Field(
        min_length=1,
        max_length=500,
    )

    @field_validator("repo_url")
    @classmethod
    def validate_repo_url(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError(
                "Repository URL cannot be empty."
            )

        return value

class RepositoryQuestionRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=8000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError(
                "Question cannot be empty."
            )

        return value

class RepositoryDeleteResponse(BaseModel):

    repository_id: str

    deleted: bool