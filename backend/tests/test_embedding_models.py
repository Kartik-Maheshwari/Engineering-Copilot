import pytest

from pydantic import ValidationError

from app.models.embedding import ChunkEmbedding


@pytest.fixture
def embedding_data():

    return {
        "chunk_id": "chunk-123",
        "repository": "test/repo",
        "branch": "main",
        "file_path": "src/main.py",
        "provider": "local",
        "model_name": "test-model",
        "dimensions": 3,
        "vector": [0.1, 0.2, 0.3],
    }


def test_create_embedding(embedding_data):

    embedding = ChunkEmbedding(**embedding_data)

    assert embedding.chunk_id == "chunk-123"
    assert embedding.repository == "test/repo"
    assert embedding.branch == "main"
    assert embedding.file_path == "src/main.py"

    assert embedding.provider == "local"
    assert embedding.model_name == "test-model"

    assert embedding.dimensions == 3
    assert embedding.vector == [0.1, 0.2, 0.3]


def test_embedding_rejects_dimension_mismatch(
    embedding_data,
):

    embedding_data["dimensions"] = 4

    with pytest.raises(
        ValidationError,
        match="Embedding dimensions must match vector length",
    ):
        ChunkEmbedding(**embedding_data)


def test_embedding_rejects_empty_vector(
    embedding_data,
):

    embedding_data["vector"] = []

    with pytest.raises(ValidationError):
        ChunkEmbedding(**embedding_data)


@pytest.mark.parametrize(
    "invalid_value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_embedding_rejects_non_finite_values(
    embedding_data,
    invalid_value,
):

    embedding_data["vector"] = [
        0.1,
        invalid_value,
        0.3,
    ]

    with pytest.raises(
        ValidationError,
        match="only finite values",
    ):
        ChunkEmbedding(**embedding_data)


@pytest.mark.parametrize(
    "field",
    [
        "chunk_id",
        "file_path",
        "provider",
        "model_name",
    ],
)
def test_embedding_rejects_empty_required_fields(
    embedding_data,
    field,
):

    embedding_data[field] = ""

    with pytest.raises(ValidationError):
        ChunkEmbedding(**embedding_data)


def test_embedding_rejects_invalid_dimensions(
    embedding_data,
):

    embedding_data["dimensions"] = 0

    with pytest.raises(ValidationError):
        ChunkEmbedding(**embedding_data)


def test_embedding_optional_provenance(
    embedding_data,
):

    embedding_data["repository"] = None
    embedding_data["branch"] = None

    embedding = ChunkEmbedding(**embedding_data)

    assert embedding.repository is None
    assert embedding.branch is None


def test_embedding_serialization(
    embedding_data,
):

    embedding = ChunkEmbedding(**embedding_data)

    serialized = embedding.model_dump_json()

    restored = ChunkEmbedding.model_validate_json(
        serialized
    )

    assert restored == embedding