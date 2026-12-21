from datetime import datetime, timezone
from uuid import uuid4

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
    RepositoryStatus,
)
from app.services.github_service import GitHubRepositoryService
from app.storage.base import RepositoryStorage


class RepositoryPersistenceService:

    def __init__(
        self,
        github_service: GitHubRepositoryService,
        storage: RepositoryStorage,
    ):
        self.github_service = github_service
        self.storage = storage

    def ingest_and_store(
        self,
        repo_url: str,
    ) -> RepositoryMetadata:

        # Fetch, filter and scan using the existing service.
        result = self.github_service.ingest_repository(
            repo_url=repo_url
        )

        repository_id = str(uuid4())

        metadata = RepositoryMetadata(
            repository_id=repository_id,
            repository=result["repository"],
            repo_url=repo_url,
            branch=result["branch"],
            status=RepositoryStatus.PROCESSING,
            total_files=result["total_files"],
            eligible_files=result["eligible_files"],
            excluded_files=result["excluded_files"],
            successful_count=result["successful_count"],
            failed_count=result["failed_count"],
            sensitive_count=result["sensitive_count"],
        )

        self.storage.save_metadata(metadata)

        try:
            # Only persist documents accepted by ingestion.
            for document_data in result["documents"]:

                document = RepositoryDocument(
                    **document_data
                )

                self.storage.save_document(
                    repository_id,
                    document,
                )

            if result["complete"]:
                metadata.status = RepositoryStatus.COMPLETED
            else:
                metadata.status = RepositoryStatus.PARTIAL

            metadata.updated_at = datetime.now(timezone.utc)

            self.storage.save_metadata(metadata)

        except Exception:
            metadata.status = RepositoryStatus.FAILED
            metadata.updated_at = datetime.now(timezone.utc)

            self.storage.save_metadata(metadata)

            raise

        return metadata