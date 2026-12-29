from pathlib import PurePosixPath

from pydantic import BaseModel, ConfigDict, Field

from app.tools.base import DeveloperTool
from app.storage.base import RepositoryStorage


class GetRepositoryTreeInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    repository_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier of the repository.",
    )


class GetRepositoryTreeTool(DeveloperTool):

    name = "get_repository_tree"

    description = (
        "Get the directory and file structure of an indexed repository. "
        "Use this tool to understand the repository layout and discover "
        "files before inspecting their contents."
    )

    input_model = GetRepositoryTreeInput

    def __init__(self, storage: RepositoryStorage):
        self.storage = storage

    def execute(self, **kwargs) -> str:
        repository_id = kwargs["repository_id"]

        documents = self.storage.list_documents(repository_id)

        if not documents:
            return "Repository is empty or no files were indexed."

        tree = {}

        for document in documents:
            file_path = PurePosixPath(document.file_path)

            current = tree

            for part in file_path.parts:
                current = current.setdefault(part, {})

        lines = ["."]

        def build_tree(node, prefix=""):
            entries = sorted(node.items())

            for index, (name, children) in enumerate(entries):
                is_last = index == len(entries) - 1

                connector = "└── " if is_last else "├── "

                lines.append(f"{prefix}{connector}{name}")

                if children:
                    extension = "    " if is_last else "│   "
                    build_tree(children, prefix + extension)

        build_tree(tree)

        return "\n".join(lines)