from abc import ABC, abstractmethod

from app.models.embedding import ChunkEmbedding
from app.models.vector_search import VectorSearchResult


class VectorStore(ABC):

    @abstractmethod
    def upsert(
        self,
        repository_id: str,
        embeddings: list[ChunkEmbedding],
    ) -> None:
        """Insert or update embeddings."""
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        repository_id: str,
        query_vector: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchResult]:
        """Return the most similar embeddings."""
        raise NotImplementedError

    @abstractmethod
    def delete_repository(
        self,
        repository_id: str,
    ) -> None:
        """Delete all embeddings for a repository."""
        raise NotImplementedError

    @abstractmethod
    def replace_repository(
        self,
        repository_id: str,
        embeddings: list[ChunkEmbedding],
    ) -> None:
        """Replace all embeddings for a repository."""
        raise NotImplementedError