from pydantic import BaseModel, ConfigDict, Field

from app.models.vector_search import VectorSearchResult
from app.services.retrieval_service import RetrievalService
from app.tools.base import DeveloperTool

class SearchRepositoryInput(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    repository_id: str = Field(min_length=1)

    query: str = Field(
        min_length=1,
        max_length=2000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )

class SearchRepositoryTool(DeveloperTool):

    name = "search_repository"

    description = (
        "Search an indexed repository using a natural language "
        "query. Returns relevant code chunks and similarity scores."
    )

    input_model = SearchRepositoryInput

    def __init__(
        self,
        retrieval_service: RetrievalService,
    ):
        self.retrieval_service = retrieval_service

    def execute(
        self,
        repository_id: str,
        query: str,
        top_k: int = 5,
    ) -> list[VectorSearchResult]:

        return self.retrieval_service.retrieve(
            repository_id=repository_id,
            query=query,
            top_k=top_k,
        )