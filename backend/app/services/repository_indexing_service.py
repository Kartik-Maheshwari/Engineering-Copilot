from time import perf_counter

from app.models.indexing import RepositoryIndexingResult
from app.models.repository import RepositoryStatus
from app.services.embedding_service import EmbeddingService
from app.storage.base import RepositoryStorage
from app.vectorstores.base import VectorStore


class RepositoryIndexingService:

    def __init__(
        self,
        storage: RepositoryStorage,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ):

        self.storage = storage
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def index_repository(
        self,
        repository_id: str,
    ) -> RepositoryIndexingResult:

        if not repository_id.strip():
            raise ValueError(
                "Repository ID cannot be empty."
            )

        metadata = self.storage.get_metadata(
            repository_id
        )

        if metadata is None:
            raise ValueError(
                "Repository not found."
            )

        if metadata.status not in {
            RepositoryStatus.COMPLETED,
            RepositoryStatus.PARTIAL,
        }:
            raise ValueError(
                "Repository ingestion must complete "
                "before indexing."
            )

        start_time = perf_counter()

        chunks = self.storage.list_chunks(
            repository_id
        )

        if not chunks:
            raise ValueError(
                "Repository contains no chunks to index."
            )

        embeddings = (
            self.embedding_service.embed_chunks(
                chunks
            )
        )

        if len(embeddings) != len(chunks):
            raise ValueError(
                "Embedding count does not match "
                "the number of chunks."
            )

        chunk_ids = {
            chunk.chunk_id
            for chunk in chunks
        }

        embedding_ids = {
            embedding.chunk_id
            for embedding in embeddings
        }

        if (
            len(chunk_ids) != len(chunks)
            or embedding_ids != chunk_ids
        ):
            raise ValueError(
                "Chunk IDs and embedding IDs do not match."
            )

        self.vector_store.replace_repository(
            repository_id=repository_id,
            embeddings=embeddings,
        )

        elapsed_time = (
            perf_counter() - start_time
        )

        return RepositoryIndexingResult(
            repository_id=repository_id,
            indexed_chunks=len(embeddings),
            provider=embeddings[0].provider,
            model_name=embeddings[0].model_name,
            dimensions=embeddings[0].dimensions,
            indexing_time_seconds=round(
                elapsed_time,
                4,
            ),
        )