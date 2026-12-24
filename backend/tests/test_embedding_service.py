from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from app.embeddings.base import EmbeddingProvider
from app.models.chunk import CodeChunk
from app.services.embedding_service import EmbeddingService

@pytest.fixture
def provider():

    mock = Mock(spec=EmbeddingProvider)

    mock.provider_name = "local"
    mock.model_name = "test-model"

    mock.embed_texts.side_effect = (
        lambda texts: [
            [0.1, 0.2, 0.3]
            for _ in texts
        ]
    )

    return mock

@pytest.fixture
def chunks():

    return [
        CodeChunk(
            chunk_id=f"chunk-{i}",
            repository="test/repo",
            branch="main",
            file_path=f"src/file_{i}.py",
            language="python",
            file_type="source",
            chunk_type="function",
            start_line=1,
            end_line=5,
            content=f"def function_{i}(): pass",
        )
        for i in range(5)
    ]

def test_embed_chunks(
    provider,
    chunks,
):

    service = EmbeddingService(provider)

    embeddings = service.embed_chunks(chunks)

    assert len(embeddings) == 5

    for chunk, embedding in zip(chunks, embeddings):

        assert embedding.chunk_id == chunk.chunk_id
        assert embedding.repository == chunk.repository
        assert embedding.branch == chunk.branch
        assert embedding.file_path == chunk.file_path

        assert embedding.provider == "local"
        assert embedding.model_name == "test-model"

        assert embedding.dimensions == 3
        assert embedding.vector == [0.1, 0.2, 0.3]

def test_empty_chunks(provider):

    service = EmbeddingService(provider)

    assert service.embed_chunks([]) == []

    provider.embed_texts.assert_not_called()

def test_batch_processing(
    provider,
    chunks,
):

    service = EmbeddingService(
        provider,
        batch_size=2,
    )

    embeddings = service.embed_chunks(chunks)

    assert len(embeddings) == 5

    assert provider.embed_texts.call_count == 3

    calls = provider.embed_texts.call_args_list

    assert len(calls[0].args[0]) == 2
    assert len(calls[1].args[0]) == 2
    assert len(calls[2].args[0]) == 1

    assert [
        embedding.chunk_id
        for embedding in embeddings
    ] == [
        chunk.chunk_id
        for chunk in chunks
    ]

@pytest.mark.parametrize(
    "batch_size",
    [0, -1, -10],
)
def test_invalid_batch_size(
    provider,
    batch_size,
):

    with pytest.raises(
        ValueError,
        match="Batch size must be greater than zero",
    ):
        EmbeddingService(
            provider,
            batch_size=batch_size,
        )

def test_incorrect_vector_count(
    provider,
    chunks,
):

    provider.embed_texts.side_effect = None

    provider.embed_texts.return_value = [
        [0.1, 0.2, 0.3]
    ]

    service = EmbeddingService(provider)

    with pytest.raises(
        ValueError,
        match="incorrect number of embeddings",
    ):
        service.embed_chunks(chunks)

def test_empty_vector(
    provider,
    chunks,
):

    provider.embed_texts.side_effect = (
        lambda texts: [[] for _ in texts]
    )

    service = EmbeddingService(provider)

    with pytest.raises(
        ValueError,
        match="empty vector",
    ):
        service.embed_chunks(chunks)

def test_inconsistent_dimensions(
    provider,
    chunks,
):

    provider.embed_texts.side_effect = None

    provider.embed_texts.return_value = [
        [0.1, 0.2],
        [0.1, 0.2, 0.3],
        [0.1, 0.2],
        [0.1, 0.2],
        [0.1, 0.2],
    ]

    service = EmbeddingService(provider)

    with pytest.raises(
        ValueError,
        match="Inconsistent embedding dimensions",
    ):
        service.embed_chunks(chunks)

def test_inconsistent_dimensions_across_batches(
    provider,
    chunks,
):

    provider.embed_texts.side_effect = [
        [[0.1, 0.2], [0.3, 0.4]],
        [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
    ]

    service = EmbeddingService(
        provider,
        batch_size=2,
    )

    with pytest.raises(
        ValueError,
        match="Inconsistent embedding dimensions",
    ):
        service.embed_chunks(chunks)

def test_non_finite_vector(
    provider,
    chunks,
):

    provider.embed_texts.side_effect = (
        lambda texts: [
            [0.1, float("nan"), 0.3]
            for _ in texts
        ]
    )

    service = EmbeddingService(provider)

    with pytest.raises(
        ValidationError,
        match="only finite values",
    ):
        service.embed_chunks(chunks)

def test_provider_failure(
    provider,
    chunks,
):

    provider.embed_texts.side_effect = (
        RuntimeError("Embedding provider failed.")
    )

    service = EmbeddingService(provider)

    with pytest.raises(
        RuntimeError,
        match="Embedding provider failed",
    ):
        service.embed_chunks(chunks)