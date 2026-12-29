from functools import lru_cache
from pathlib import Path

from app.config.settings import get_settings

from app.embeddings.local_provider import (
    LocalEmbeddingProvider,
)
from app.llms.gemini import GeminiLLMProvider

from app.services.context_service import (
    ContextConstructionService,
)
from app.services.embedding_service import EmbeddingService
from app.services.github_service import GitHubRepositoryService
from app.services.prompt_service import PromptConstructionService

from app.services.repository_indexing_service import (
    RepositoryIndexingService,
)
from app.services.repository_persistence_service import (
    RepositoryPersistenceService,
)
from app.services.repository_qa_service import (
    RepositoryQAService,
)
from app.services.repository_workflow_service import (
    RepositoryWorkflowService,
)
from app.services.retrieval_service import RetrievalService

from app.storage.factory import create_repository_storage
from app.vectorstores.sqlite import SQLiteVectorStore

@lru_cache
def get_repository_storage():
    return create_repository_storage(
        get_settings()
    )

@lru_cache
def get_vector_store():

    db_path = Path("data/vectors/repositories.db")

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    return SQLiteVectorStore(
        db_path=db_path,
    )

@lru_cache
def get_embedding_provider():

    return LocalEmbeddingProvider()

@lru_cache
def get_workflow_service():

    storage = get_repository_storage()

    persistence_service = RepositoryPersistenceService(
        github_service=GitHubRepositoryService(),
        storage=storage,
    )

    embedding_service = EmbeddingService(
        provider=get_embedding_provider(),
    )

    indexing_service = RepositoryIndexingService(
        storage=storage,
        embedding_service=embedding_service,
        vector_store=get_vector_store(),
    )

    return RepositoryWorkflowService(
        persistence_service=persistence_service,
        indexing_service=indexing_service,
    )

@lru_cache
def get_repository_qa_service():

    retrieval_service = RetrievalService(
        embedding_provider=get_embedding_provider(),
        vector_store=get_vector_store(),
    )

    context_service = ContextConstructionService(
        storage=get_repository_storage(),
    )

    prompt_service = PromptConstructionService()

    return RepositoryQAService(
        retrieval_service=retrieval_service,
        context_service=context_service,
        prompt_service=prompt_service,
        llm_provider=get_llm_provider(),
    )

@lru_cache
def get_llm_provider():

    settings = get_settings()

    return GeminiLLMProvider(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_model,
    )