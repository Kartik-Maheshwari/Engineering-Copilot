from abc import ABC, abstractmethod

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
)


class RepositoryStorage(ABC):

    @abstractmethod
    def save_metadata(
        self,
        metadata: RepositoryMetadata,
    ) -> None:
        """Create or update repository metadata."""
        raise NotImplementedError

    @abstractmethod
    def get_metadata(
        self,
        repository_id: str,
    ) -> RepositoryMetadata | None:
        """Return repository metadata, if available."""
        raise NotImplementedError

    @abstractmethod
    def save_document(
        self,
        repository_id: str,
        document: RepositoryDocument,
    ) -> None:
        """Save a sanitized repository document."""
        raise NotImplementedError

    @abstractmethod
    def get_document(
        self,
        repository_id: str,
        file_path: str,
    ) -> RepositoryDocument | None:
        """Retrieve a document by repository and path."""
        raise NotImplementedError

    @abstractmethod
    def list_documents(
        self,
        repository_id: str,
    ) -> list[RepositoryDocument]:
        """Return stored documents for a repository."""
        raise NotImplementedError

    @abstractmethod
    def delete_repository(
        self,
        repository_id: str,
    ) -> None:
        """Delete repository metadata and documents."""
        raise NotImplementedError