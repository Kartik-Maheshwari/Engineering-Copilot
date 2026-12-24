import hashlib
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
    RepositoryStatus,
)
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
def metadata():
    return RepositoryMetadata(
        repository_id="repo-123",
        repository="test/example",
        repo_url="https://github.com/test/example",
        branch="main",
        status=RepositoryStatus.COMPLETED,
        total_files=10,
        eligible_files=5,
        excluded_files=5,
        successful_count=5,
    )


@pytest.fixture
def document():
    return RepositoryDocument(
        repository="test/example",
        branch="main",
        file_path="app/main.py",
        file_name="main.py",
        size=12,
        content="print('hi')",
    )


def test_save_metadata(storage, s3_client, metadata):
    storage.save_metadata(metadata)

    s3_client.put_object.assert_called_once()

    kwargs = s3_client.put_object.call_args.kwargs

    assert kwargs["Bucket"] == "test-repository-bucket"
    assert kwargs["ContentType"] == "application/json"
    assert kwargs["Key"].endswith("/metadata.json")

    saved = RepositoryMetadata.model_validate_json(
        kwargs["Body"]
    )

    assert saved == metadata


def test_get_metadata(storage, s3_client, metadata):
    s3_client.get_object.return_value = {
        "Body": BytesIO(
            metadata.model_dump_json().encode("utf-8")
        )
    }

    result = storage.get_metadata("repo-123")

    assert result == metadata


def test_get_missing_metadata(storage, s3_client):
    s3_client.get_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "NoSuchKey",
                "Message": "Not found",
            }
        },
        "GetObject",
    )

    assert storage.get_metadata("repo-123") is None


def test_save_document(storage, s3_client, document):
    storage.save_document("repo-123", document)

    s3_client.put_object.assert_called_once()

    kwargs = s3_client.put_object.call_args.kwargs

    expected_hash = hashlib.sha256(
        document.file_path.encode("utf-8")
    ).hexdigest()

    assert kwargs["Key"].endswith(
        f"/documents/{expected_hash}.json"
    )

    saved = RepositoryDocument.model_validate_json(
        kwargs["Body"]
    )

    assert saved == document


def test_get_document(storage, s3_client, document):
    s3_client.get_object.return_value = {
        "Body": BytesIO(
            document.model_dump_json().encode("utf-8")
        )
    }

    result = storage.get_document(
        "repo-123",
        document.file_path,
    )

    assert result == document


def test_get_missing_document(storage, s3_client):
    s3_client.get_object.side_effect = ClientError(
        {
            "Error": {
                "Code": "NoSuchKey",
                "Message": "Not found",
            }
        },
        "GetObject",
    )

    result = storage.get_document(
        "repo-123",
        "missing.py",
    )

    assert result is None


def test_list_documents(storage, s3_client, document):
    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator

    paginator.paginate.return_value = [
        {
            "Contents": [
                {"Key": "documents/file1.json"}
            ]
        }
    ]

    s3_client.get_object.return_value = {
        "Body": BytesIO(
            document.model_dump_json().encode("utf-8")
        )
    }

    result = storage.list_documents("repo-123")

    assert len(result) == 1
    assert result[0] == document


def test_list_empty_documents(storage, s3_client):
    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator
    paginator.paginate.return_value = [{}]

    assert storage.list_documents("repo-123") == []


def test_delete_repository(storage, s3_client):
    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator

    paginator.paginate.return_value = [
        {
            "Contents": [
                {"Key": "repositories/test/metadata.json"},
                {"Key": "repositories/test/documents/a.json"},
            ]
        }
    ]

    s3_client.delete_objects.return_value = {}

    storage.delete_repository("repo-123")

    s3_client.delete_objects.assert_called_once()

    kwargs = s3_client.delete_objects.call_args.kwargs

    assert kwargs["Bucket"] == "test-repository-bucket"
    assert len(kwargs["Delete"]["Objects"]) == 2


def test_delete_repository_failure(storage, s3_client):
    paginator = MagicMock()

    s3_client.get_paginator.return_value = paginator

    paginator.paginate.return_value = [
        {
            "Contents": [
                {"Key": "repositories/test/metadata.json"}
            ]
        }
    ]

    s3_client.delete_objects.return_value = {
        "Errors": [
            {
                "Key": "repositories/test/metadata.json",
                "Code": "AccessDenied",
            }
        ]
    }

    with pytest.raises(RuntimeError, match="S3 deletion failed"):
        storage.delete_repository("repo-123")


def test_s3_access_denied_is_not_ignored(storage, s3_client):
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
        storage.get_metadata("repo-123")


def test_empty_storage_key_rejected(storage):
    with pytest.raises(ValueError):
        storage.get_metadata("")

def test_s3_document_provenance_preserved(
    storage,
    s3_client,
    document,
):

    storage.save_document(
        "repo-123",
        document,
    )

    saved_body = (
        s3_client.put_object.call_args.kwargs["Body"]
    )

    saved = RepositoryDocument.model_validate_json(
        saved_body
    )

    assert saved.repository == "test/example"
    assert saved.branch == "main"