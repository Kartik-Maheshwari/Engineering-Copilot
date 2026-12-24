from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.embeddings.local_provider import LocalEmbeddingProvider


@pytest.fixture
def mock_model():

    with patch(
        "app.embeddings.local_provider.SentenceTransformer"
    ) as model_class:

        model = MagicMock()

        model_class.return_value = model

        yield model, model_class


def test_provider_properties(mock_model):

    _, model_class = mock_model

    provider = LocalEmbeddingProvider()

    assert provider.provider_name == "local"

    assert provider.model_name == (
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    model_class.assert_called_once_with(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )


def test_embed_texts(mock_model):

    model, _ = mock_model

    model.encode.return_value = np.array([
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ])

    provider = LocalEmbeddingProvider()

    result = provider.embed_texts([
        "def add(a, b): return a + b",
        "def subtract(a, b): return a - b",
    ])

    assert len(result) == 2

    assert len(result[0]) == 3

    assert result[0] == pytest.approx([
        0.1, 0.2, 0.3
    ])

    model.encode.assert_called_once_with(
        [
            "def add(a, b): return a + b",
            "def subtract(a, b): return a - b",
        ],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )


def test_embed_empty_texts(mock_model):

    model, _ = mock_model

    provider = LocalEmbeddingProvider()

    result = provider.embed_texts([])

    assert result == []

    model.encode.assert_not_called()


def test_custom_model_configuration(mock_model):

    _, model_class = mock_model

    provider = LocalEmbeddingProvider(
        model_name="custom-model",
        device="cpu",
    )

    assert provider.model_name == "custom-model"

    model_class.assert_called_once_with(
        "custom-model",
        device="cpu",
    )


def test_model_loaded_only_once(mock_model):

    model, model_class = mock_model

    model.encode.return_value = np.array([
        [0.1, 0.2, 0.3]
    ])

    provider = LocalEmbeddingProvider()

    provider.embed_texts(["first"])

    provider.embed_texts(["second"])

    assert model_class.call_count == 1

    assert model.encode.call_count == 2


def test_embedding_failure_propagates(mock_model):

    model, _ = mock_model

    model.encode.side_effect = RuntimeError(
        "Embedding failed"
    )

    provider = LocalEmbeddingProvider()

    with pytest.raises(
        RuntimeError,
        match="Embedding failed",
    ):

        provider.embed_texts(["sample code"])