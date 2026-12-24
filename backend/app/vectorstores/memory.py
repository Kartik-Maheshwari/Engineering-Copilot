from math import sqrt, isfinite

from app.models.embedding import ChunkEmbedding
from app.models.vector_search import VectorSearchResult
from app.vectorstores.base import VectorStore


class InMemoryVectorStore(VectorStore):

    def __init__(self):

        self._vectors: dict[
            str,
            dict[str, ChunkEmbedding],
        ] = {}

    def upsert(
        self,
        repository_id: str,
        embeddings: list[ChunkEmbedding],
    ) -> None:

        if not embeddings:
            return

        existing = self._vectors.get(repository_id, {})

        combined = {
            **existing,
            **{
                embedding.chunk_id: embedding
                for embedding in embeddings
            },
        }

        spaces = {
            (
                embedding.provider,
                embedding.model_name,
                embedding.dimensions,
            )
            for embedding in combined.values()
        }

        if len(spaces) != 1:
            raise ValueError(
                "Embeddings must use the same provider, "
                "model and dimensions."
            )

        self._vectors[repository_id] = combined

    def search(
        self,
        repository_id: str,
        query_vector: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchResult]:

        if top_k < 1:
            raise ValueError(
                "top_k must be greater than zero."
            )

        if not query_vector:
            raise ValueError(
                "Query vector cannot be empty."
            )

        if not all(isfinite(value) for value in query_vector):
            raise ValueError(
                "Query vector must contain finite values."
            )

        if not any(query_vector):
            raise ValueError(
                "Query vector cannot be a zero vector."
            )

        embeddings = self._vectors.get(
            repository_id,
            {},
        )

        results: list[VectorSearchResult] = []

        for embedding in embeddings.values():

            if len(query_vector) != embedding.dimensions:
                raise ValueError(
                    "Query dimensions do not match "
                    "stored embeddings."
                )

            score = self._cosine_similarity(
                query_vector,
                embedding.vector,
            )

            results.append(
                VectorSearchResult(
                    embedding=embedding,
                    score=score,
                )
            )

        results.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        return results[:top_k]

    def delete_repository(
        self,
        repository_id: str,
    ) -> None:

        self._vectors.pop(
            repository_id,
            None,
        )

    @staticmethod
    def _cosine_similarity(
        a: list[float],
        b: list[float],
    ) -> float:

        dot_product = sum(
            x * y
            for x, y in zip(a, b)
        )

        norm_a = sqrt(
            sum(x * x for x in a)
        )

        norm_b = sqrt(
            sum(y * y for y in b)
        )

        if norm_a == 0 or norm_b == 0:
            return 0.0

        score = dot_product / (norm_a * norm_b)

        return max(-1.0, min(1.0, score))

    def replace_repository(
        self,
        repository_id: str,
        embeddings: list[ChunkEmbedding],
    ) -> None:

        if not embeddings:
            self.delete_repository(repository_id)
            return

        spaces = {
            (
                embedding.provider,
                embedding.model_name,
                embedding.dimensions,
            )
            for embedding in embeddings
        }

        if len(spaces) != 1:
            raise ValueError(
                "Embeddings must use the same provider, "
                "model and dimensions."
            )

        replacement = {
            embedding.chunk_id: embedding
            for embedding in embeddings
        }

        self._vectors[repository_id] = replacement