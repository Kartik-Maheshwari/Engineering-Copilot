from functools import lru_cache

from app.dependencies.repository import (
    get_repository_storage,
    get_vector_store,
    get_embedding_provider,
)

from app.services.retrieval_service import RetrievalService

from app.tools.registry import ToolRegistry

from app.tools.search_repository import SearchRepositoryTool
from app.tools.get_file import GetFileTool
from app.tools.find_function import FindFunctionTool
from app.tools.get_dependencies import GetDependenciesTool
from app.tools.get_repository_tree import GetRepositoryTreeTool


@lru_cache
def get_tool_registry() -> ToolRegistry:

    storage = get_repository_storage()

    retrieval_service = RetrievalService(
        embedding_provider=get_embedding_provider(),
        vector_store=get_vector_store(),
    )

    registry = ToolRegistry()

    registry.register(
        SearchRepositoryTool(
            retrieval_service=retrieval_service,
            storage=storage,
        )
    )

    registry.register(
        GetFileTool(storage=storage)
    )

    registry.register(
        FindFunctionTool(storage=storage)
    )

    registry.register(
        GetDependenciesTool(storage=storage)
    )

    registry.register(
        GetRepositoryTreeTool(storage=storage)
    )

    return registry