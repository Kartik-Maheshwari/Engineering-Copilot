from datetime import datetime, timezone
from pathlib import PurePosixPath
from uuid import uuid4

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
    RepositoryStatus,
)
from app.services.github_service import GitHubRepositoryService
from app.services.code_chunking_service import CodeChunkingService
from app.storage.base import RepositoryStorage


FILE_METADATA = {
    ".py": ("python", "source"),
    ".js": ("javascript", "source"),
    ".jsx": ("javascript", "source"),
    ".ts": ("typescript", "source"),
    ".tsx": ("typescript", "source"),
    ".md": ("markdown", "documentation"),
    ".txt": ("text", "documentation"),
    ".rst": ("restructuredtext", "documentation"),
    ".html": ("html", "source"),
    ".css": ("css", "source"),
    ".tf": ("terraform", "infrastructure"),
    ".tfvars": ("terraform", "configuration"),
    ".yaml": ("yaml", "configuration"),
    ".yml": ("yaml", "configuration"),
    ".json": ("json", "configuration"),
    ".toml": ("toml", "configuration"),
    ".sh": ("shell", "source"),
}


class RepositoryPersistenceService:

    def __init__(
        self,
        github_service: GitHubRepositoryService,
        storage: RepositoryStorage,
        chunking_service: CodeChunkingService | None = None,
    ):
        self.github_service = github_service
        self.storage = storage

        self.chunking_service = (
            chunking_service
            if chunking_service is not None
            else CodeChunkingService()
        )

    @staticmethod
    def get_file_metadata(
        file_path: str,
    ) -> tuple[str, str]:

        extension = PurePosixPath(file_path).suffix.lower()

        return FILE_METADATA.get(
            extension,
            ("unknown", "text"),
        )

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
            # Only process documents accepted by ingestion.
            for document_data in result["documents"]:

                document = RepositoryDocument(
                    **document_data
                )

                # Persist the accepted document.
                self.storage.save_document(
                    repository_id,
                    document,
                )

                # Determine language and file type.
                language, file_type = self.get_file_metadata(
                    document.file_path
                )

                # Generate code-aware chunks.
                chunks = self.chunking_service.chunk_document(
                    document=document,
                    language=language,
                    file_type=file_type,
                )

                # Persist generated chunks.
                for chunk in chunks:
                    self.storage.save_chunk(
                        repository_id,
                        chunk,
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