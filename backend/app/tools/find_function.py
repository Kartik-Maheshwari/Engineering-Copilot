from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.chunk import CodeChunk
from app.storage.base import RepositoryStorage
from app.tools.base import DeveloperTool

class FindFunctionInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    repository_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier of the indexed repository.",
    )

    name: str = Field(
        ...,
        min_length=1,
        description="Exact name of the function or method to locate.",
    )

class FindFunctionTool(DeveloperTool):

    name = "find_function"

    description = (
        "Find functions or methods by exact name within an indexed "
        "repository. Returns matching code chunks with file paths "
        "and line information."
    )

    input_model = FindFunctionInput

    def __init__(self, storage: RepositoryStorage):
        self.storage = storage

    def execute(self, **kwargs: Any) -> list[CodeChunk]:
        repository_id = kwargs["repository_id"]
        name = kwargs["name"]

        chunks = self.storage.list_chunks(repository_id)

        return [
            chunk
            for chunk in chunks
            if chunk.chunk_type in {"function", "method"}
            and chunk.symbol_name == name
        ]