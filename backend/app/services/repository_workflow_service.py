from app.models.repository import RepositoryStatus
from app.models.repository_workflow import RepositoryWorkflowResult
from app.services.repository_indexing_service import (
    RepositoryIndexingService,
)
from app.services.repository_persistence_service import (
    RepositoryPersistenceService,
)


class RepositoryWorkflowService:

    def __init__(
        self,
        persistence_service: RepositoryPersistenceService,
        indexing_service: RepositoryIndexingService,
    ):

        self.persistence_service = persistence_service
        self.indexing_service = indexing_service

    def process_repository(
        self,
        repo_url: str,
    ) -> RepositoryWorkflowResult:

        # Step 1: Ingest, scan, chunk and persist.
        metadata = self.persistence_service.ingest_and_store(
            repo_url=repo_url,
        )

        # Step 2: Validate ingestion status.
        if metadata.status not in {
            RepositoryStatus.COMPLETED,
            RepositoryStatus.PARTIAL,
        }:
            raise ValueError(
                "Repository ingestion must complete "
                "before indexing."
            )

        # Step 3: Generate embeddings and store vectors.
        indexing_result = self.indexing_service.index_repository(
            repository_id=metadata.repository_id,
        )

        # Step 4: Return the unified result.
        return RepositoryWorkflowResult(
            repository=metadata,
            indexing=indexing_result,
        )