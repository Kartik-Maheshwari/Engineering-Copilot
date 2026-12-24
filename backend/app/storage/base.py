from abc import ABC, abstractmethod

from app.models.chunk import CodeChunk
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

    # ---------------------------------
    # Code Chunk Persistence
    # ---------------------------------

    @abstractmethod
    def save_chunk(
        self,
        repository_id: str,
        chunk: CodeChunk,
    ) -> None:
        """Save a code chunk for a repository."""
        raise NotImplementedError

    @abstractmethod
    def get_chunk(
        self,
        repository_id: str,
        chunk_id: str,
    ) -> CodeChunk | None:
        """Retrieve a code chunk by its ID."""
        raise NotImplementedError

    @abstractmethod
    def list_chunks(
        self,
        repository_id: str,
    ) -> list[CodeChunk]:
        """Return stored code chunks for a repository."""
        raise NotImplementedError

    @abstractmethod
    def delete_repository(
        self,
        repository_id: str,
    ) -> None:
        """Delete repository metadata, documents and chunks."""
        raise NotImplementedError