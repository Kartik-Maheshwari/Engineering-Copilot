from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.repository import RepositoryDocument
from app.storage.base import RepositoryStorage
from app.tools.base import DeveloperTool


class GetDependenciesInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    repository_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier of the indexed repository.",
    )


class GetDependenciesTool(DeveloperTool):

    name = "get_dependencies"

    description = (
        "Retrieve dependency manifest files from an indexed "
        "repository to identify its declared libraries, packages "
        "and dependencies."
    )

    input_model = GetDependenciesInput

    MANIFEST_FILES = frozenset({
        "requirements.txt",
        "pyproject.toml",
        "pipfile",
        "setup.py",
        "setup.cfg",
        "package.json",
        "pom.xml",
        "go.mod",
        "cargo.toml",
        "build.gradle",
        "build.gradle.kts",
        "gemfile",
        "composer.json",
    })

    def __init__(self, storage: RepositoryStorage):
        self.storage = storage

    def execute(
        self,
        **kwargs: Any,
    ) -> list[RepositoryDocument]:

        repository_id = kwargs["repository_id"]

        documents = self.storage.list_documents(
            repository_id
        )

        return [
            document
            for document in documents
            if document.file_path.rsplit("/", 1)[-1].lower()
            in self.MANIFEST_FILES
        ]