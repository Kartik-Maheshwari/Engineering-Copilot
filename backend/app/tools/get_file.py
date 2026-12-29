from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.repository import RepositoryDocument
from app.storage.base import RepositoryStorage
from app.tools.base import DeveloperTool

class GetFileInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    repository_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier of the indexed repository.",
    )

    file_path: str = Field(
        ...,
        min_length=1,
        description="Exact relative path of the file in the repository.",
    )

class GetFileTool(DeveloperTool):

    name = "get_file"

    description = (
        "Retrieve the complete contents of a file from an indexed "
        "repository using its exact relative file path."
    )

    input_model = GetFileInput

    def __init__(self, storage: RepositoryStorage):
        self.storage = storage

    def execute(self, **kwargs: Any) -> RepositoryDocument | None:
        return self.storage.get_document(
            repository_id=kwargs["repository_id"],
            file_path=kwargs["file_path"],
        )