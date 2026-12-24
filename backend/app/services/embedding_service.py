from app.embeddings.base import EmbeddingProvider
from app.models.chunk import CodeChunk
from app.models.embedding import ChunkEmbedding

class EmbeddingService:

    def __init__(
        self,
        provider: EmbeddingProvider,
        batch_size: int = 32,
    ):

        if batch_size < 1:
            raise ValueError(
                "Batch size must be greater than zero."
            )

        self.provider = provider
        self.batch_size = batch_size

    def embed_chunks(
        self,
        chunks: list[CodeChunk],
    ) -> list[ChunkEmbedding]:

        if not chunks:
            return []

        embeddings: list[ChunkEmbedding] = []

        expected_dimensions: int | None = None

        for index in range(
            0,
            len(chunks),
            self.batch_size,
        ):

            batch = chunks[
                index:index + self.batch_size
            ]

            texts = [
                chunk.content
                for chunk in batch
            ]

            vectors = self.provider.embed_texts(
                texts
            )

            if len(vectors) != len(batch):
                raise ValueError(
                    "Provider returned an incorrect "
                    "number of embeddings."
                )

            for chunk, vector in zip(
                batch,
                vectors,
            ):

                if not vector:
                    raise ValueError(
                        "Provider returned an empty vector."
                    )

                dimensions = len(vector)

                if expected_dimensions is None:
                    expected_dimensions = dimensions

                elif dimensions != expected_dimensions:
                    raise ValueError(
                        "Inconsistent embedding dimensions."
                    )

                embedding = ChunkEmbedding(
                    chunk_id=chunk.chunk_id,
                    repository=chunk.repository,
                    branch=chunk.branch,
                    file_path=chunk.file_path,
                    provider=self.provider.provider_name,
                    model_name=self.provider.model_name,
                    dimensions=dimensions,
                    vector=vector,
                )

                embeddings.append(embedding)

        return embeddings