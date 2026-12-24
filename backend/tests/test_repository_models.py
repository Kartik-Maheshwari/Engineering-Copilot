from datetime import timezone

import pytest
from pydantic import ValidationError

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
    RepositoryStatus,
)
from app.storage.base import RepositoryStorage


def test_repository_metadata_defaults():

    metadata = RepositoryMetadata(
        repository_id="test-repo-123",
        repository="test/repo",
        repo_url="https://github.com/test/repo",
        branch="main",
    )

    assert metadata.status == RepositoryStatus.PENDING
    assert metadata.total_files == 0
    assert metadata.successful_count == 0
    assert metadata.sensitive_count == 0
    assert metadata.created_at.tzinfo == timezone.utc
    assert metadata.updated_at.tzinfo == timezone.utc


def test_repository_document_creation():

    document = RepositoryDocument(
        file_path="src/main.py",
        file_name="main.py",
        size=20,
        sha="abc123",
        content="print('Hello')",
    )

    assert document.file_path == "src/main.py"
    assert document.content == "print('Hello')"
    assert document.sha == "abc123"


def test_negative_document_size_rejected():

    with pytest.raises(ValidationError):

        RepositoryDocument(
            file_path="main.py",
            size=-1,
            content="print('Hello')",
        )


def test_negative_repository_count_rejected():

    with pytest.raises(ValidationError):

        RepositoryMetadata(
            repository_id="test-repo-123",
            repository="test/repo",
            repo_url="https://github.com/test/repo",
            branch="main",
            total_files=-1,
        )


def test_storage_interface_is_abstract():

    with pytest.raises(TypeError):

        RepositoryStorage()

def test_legacy_document_without_provenance():

    legacy_json = """
    {
        "file_path": "src/main.py",
        "file_name": "main.py",
        "size": 14,
        "sha": "abc123",
        "content": "print('Hello')"
    }
    """

    document = RepositoryDocument.model_validate_json(
        legacy_json
    )

    assert document.repository is None
    assert document.branch is None
    assert document.file_path == "src/main.py"