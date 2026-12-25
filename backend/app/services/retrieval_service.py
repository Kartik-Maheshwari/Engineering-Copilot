from app.embeddings.base import EmbeddingProvider
from app.models.vector_search import VectorSearchResult
from app.vectorstores.base import VectorStore


class RetrievalService:

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
        min_similarity_score: float = 0.35,
    ):

        if not -1.0 <= min_similarity_score <= 1.0:
            raise ValueError(
                "min_similarity_score must be between -1 and 1."
            )

        self.embedding_provider = embedding_provider
        self.vector_store = vector_store
        self.min_similarity_score = min_similarity_score

    def retrieve(
        self,
        repository_id: str,
        query: str,
        top_k: int = 5,
    ) -> list[VectorSearchResult]:

        if not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        if not repository_id.strip():
            raise ValueError(
                "Repository ID cannot be empty."
            )

        if top_k < 1:
            raise ValueError(
                "top_k must be greater than zero."
            )

        vectors = self.embedding_provider.embed_texts(
            [query.strip()]
        )

        if len(vectors) != 1:
            raise ValueError(
                "Provider must return exactly one query embedding."
            )

        results = self.vector_store.search(
            repository_id=repository_id,
            query_vector=vectors[0],
            top_k=top_k,
        )

        return [
            result
            for result in results
            if result.score >= self.min_similarity_score
        ]