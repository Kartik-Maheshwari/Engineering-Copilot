import hashlib
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from app.models.chunk import CodeChunk
from app.storage.s3 import S3RepositoryStorage

@pytest.fixture
def s3_client():
    return MagicMock()

@pytest.fixture
def storage(s3_client):
    return S3RepositoryStorage(
        bucket_name="test-repository-bucket",
        s3_client=s3_client,
    )

@pytest.fixture
def chunk():
    return CodeChunk(
        chunk_id="chunk-001",
        repository="test/repo",
        branch="main",
        file_path="src/main.py",
        language="python",
        file_type="py",
        chunk_type="function",
        symbol_name="hello",
        parent_symbol=None,
        start_line=1,
        end_line=2,
        content="def hello():\n    return 'Hello'\n",
    )

def test_save_chunk(storage, s3_client, chunk):

    storage.save_chunk("repo-123", chunk)

    s3_client.put_object.assert_called_once()

    kwargs = s3_client.put_object.call_args.kwargs

    expected_hash = hashlib.sha256(
        chunk.chunk_id.encode("utf-8")
    ).hexdigest()

    assert kwargs["Bucket"] == "test-repository-bucket"
    assert kwargs["ContentType"] == "application/json"

    assert kwargs["Key"].endswith(
        f"/chunks/{expected_hash}.json"
    )

    saved = CodeChunk.model_validate_json(
        kwargs["Body"]
    )

    assert saved == chunk

def test_get_chunk(storage, s3_client, chunk):

    s3_client.get_object.return_value = {
        "Body": BytesIO(
            chunk.model_dump_json().encode("utf-8")
        )
    }

    result = storage.get_chunk(
        "repo-123",
        chunk.chunk_id,
    )

    assert result == chunk

def test_get_missing_chunk(storage, s3_client):

    s3_client.get_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "NoSuchKey",
                "Message": "Not found",
            }
        },
        "GetObject",
    )

    assert storage.get_chunk(
        "repo-123",
        "missing-chunk",
    ) is None

def test_list_chunks(storage, s3_client, chunk):

    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator

    paginator.paginate.return_value = [
        {
            "Contents": [
                {"Key": "chunks/chunk1.json"}
            ]
        }
    ]

    s3_client.get_object.return_value = {
        "Body": BytesIO(
            chunk.model_dump_json().encode("utf-8")
        )
    }

    result = storage.list_chunks("repo-123")

    assert len(result) == 1
    assert result[0] == chunk

def test_list_empty_chunks(storage, s3_client):

    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator
    paginator.paginate.return_value = [{}]

    assert storage.list_chunks("repo-123") == []

def test_chunk_access_denied_is_not_ignored(
    storage,
    s3_client,
):

    s3_client.get_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDenied",
                "Message": "Access denied",
            }
        },
        "GetObject",
    )

    with pytest.raises(ClientError):
        storage.get_chunk("repo-123", "chunk-001")

def test_empty_chunk_key_rejected(storage):

    with pytest.raises(ValueError):
        storage.get_chunk("repo-123", "")

def test_chunk_repository_prefix_isolation(storage):

    first_key = storage._chunk_key(
        "repo-one",
        "chunk-001",
    )

    second_key = storage._chunk_key(
        "repo-two",
        "chunk-001",
    )

    assert first_key != second_key

def test_delete_repository_includes_chunks(
    storage,
    s3_client,
):

    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator

    paginator.paginate.return_value = [
        {
            "Contents": [
                {"Key": "repositories/test/metadata.json"},
                {"Key": "repositories/test/documents/a.json"},
                {"Key": "repositories/test/chunks/b.json"},
            ]
        }
    ]

    s3_client.delete_objects.return_value = {}

    storage.delete_repository("repo-123")

    s3_client.delete_objects.assert_called_once()

    kwargs = s3_client.delete_objects.call_args.kwargs

    deleted_keys = [
        obj["Key"]
        for obj in kwargs["Delete"]["Objects"]
    ]

    assert "repositories/test/chunks/b.json" in deleted_keys