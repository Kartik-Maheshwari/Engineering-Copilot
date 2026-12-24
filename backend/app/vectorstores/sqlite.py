import sqlite3
from contextlib import closing
from math import isfinite
from pathlib import Path

from app.models.embedding import ChunkEmbedding
from app.models.vector_search import VectorSearchResult
from app.vectorstores.base import VectorStore
from app.vectorstores.memory import InMemoryVectorStore


class SQLiteVectorStore(VectorStore):

    def __init__(self, db_path: str | Path):

        self.db_path = str(db_path)

        if self.db_path == ":memory:":
            raise ValueError(
                "A persistent database file path is required."
            )

        self._initialize()

    def _initialize(self):

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS embeddings (
                        repository_id TEXT NOT NULL,
                        chunk_id TEXT NOT NULL,
                        payload TEXT NOT NULL,
                        PRIMARY KEY (repository_id, chunk_id)
                    )
                    """
                )

    def upsert(
        self,
        repository_id: str,
        embeddings: list[ChunkEmbedding],
    ) -> None:

        if not embeddings:
            return

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                rows = conn.execute(
                    """
                    SELECT chunk_id, payload
                    FROM embeddings
                    WHERE repository_id = ?
                    """,
                    (repository_id,),
                ).fetchall()

                combined = {
                    chunk_id: ChunkEmbedding.model_validate_json(payload)
                    for chunk_id, payload in rows
                }

                for embedding in embeddings:
                    combined[embedding.chunk_id] = embedding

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

                conn.executemany(
                    """
                    INSERT INTO embeddings (
                        repository_id, chunk_id, payload
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(repository_id, chunk_id)
                    DO UPDATE SET payload = excluded.payload
                    """,
                    [
                        (
                            repository_id,
                            embedding.chunk_id,
                            embedding.model_dump_json(),
                        )
                        for embedding in embeddings
                    ],
                )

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

        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute(
                """
                SELECT payload
                FROM embeddings
                WHERE repository_id = ?
                """,
                (repository_id,),
            ).fetchall()

        results = []

        for (payload,) in rows:

            embedding = ChunkEmbedding.model_validate_json(
                payload
            )

            if len(query_vector) != embedding.dimensions:
                raise ValueError(
                    "Query dimensions do not match "
                    "stored embeddings."
                )

            score = InMemoryVectorStore._cosine_similarity(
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

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    """
                    DELETE FROM embeddings
                    WHERE repository_id = ?
                    """,
                    (repository_id,),
                )

    def replace_repository(
        self,
        repository_id: str,
        embeddings: list[ChunkEmbedding],
    ) -> None:

        spaces = {
            (
                embedding.provider,
                embedding.model_name,
                embedding.dimensions,
            )
            for embedding in embeddings
        }

        if len(spaces) > 1:
            raise ValueError(
                "Embeddings must use the same provider, "
                "model and dimensions."
            )

        rows = [
            (
                repository_id,
                embedding.chunk_id,
                embedding.model_dump_json(),
            )
            for embedding in embeddings
        ]

        with closing(
            sqlite3.connect(self.db_path)
        ) as conn:

            with conn:

                conn.execute("BEGIN IMMEDIATE")

                conn.execute(
                    """
                    DELETE FROM embeddings
                    WHERE repository_id = ?
                    """,
                    (repository_id,),
                )

                conn.executemany(
                    """
                    INSERT INTO embeddings (
                        repository_id,
                        chunk_id,
                        payload
                    )
                    VALUES (?, ?, ?)
                    """,
                    rows,
                )