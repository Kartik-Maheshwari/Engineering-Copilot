from pydantic import BaseModel, ConfigDict, Field

from app.models.repository_search import RepositorySearchResult
from app.services.retrieval_service import RetrievalService
from app.storage.base import RepositoryStorage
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
        "query. Returns relevant source code chunks, file paths, "
        "symbols, line numbers and similarity scores."
    )

    input_model = SearchRepositoryInput

    def __init__(
        self,
        retrieval_service: RetrievalService,
        storage: RepositoryStorage,
    ):

        self.retrieval_service = retrieval_service
        self.storage = storage

    def execute(
        self,
        repository_id: str,
        query: str,
        top_k: int = 5,
    ) -> list[RepositorySearchResult]:

        search_results = self.retrieval_service.retrieve(
            repository_id=repository_id,
            query=query,
            top_k=top_k,
        )

        results = []

        for result in search_results:

            chunk = self.storage.get_chunk(
                repository_id=repository_id,
                chunk_id=result.embedding.chunk_id,
            )

            if chunk is None:
                continue

            results.append(
                RepositorySearchResult(
                    chunk_id=chunk.chunk_id,
                    file_path=chunk.file_path,
                    language=chunk.language,
                    chunk_type=chunk.chunk_type,
                    symbol_name=chunk.symbol_name,
                    parent_symbol=chunk.parent_symbol,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    content=chunk.content,
                    score=result.score,
                )
            )

        return results