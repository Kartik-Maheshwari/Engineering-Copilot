import pytest

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
    RepositoryStatus,
)
from app.storage.local import LocalRepositoryStorage


@pytest.fixture
def storage(tmp_path):
    return LocalRepositoryStorage(
        root_dir=tmp_path / "repositories"
    )


@pytest.fixture
def metadata():
    return RepositoryMetadata(
        repository_id="test-repo-123",
        repository="test/repo",
        repo_url="https://github.com/test/repo",
        branch="main",
    )


@pytest.fixture
def document():
    return RepositoryDocument(
        repository="test/repo",
        branch="main",
        file_path="src/main.py",
        file_name="main.py",
        size=14,
        sha="abc123",
        content="print('Hello')",
    )


def test_save_and_get_metadata(storage, metadata):

    storage.save_metadata(metadata)

    result = storage.get_metadata(
        metadata.repository_id
    )

    assert result is not None
    assert result == metadata


def test_metadata_update(storage, metadata):

    storage.save_metadata(metadata)

    metadata.status = RepositoryStatus.COMPLETED
    metadata.successful_count = 5

    storage.save_metadata(metadata)

    result = storage.get_metadata(
        metadata.repository_id
    )

    assert result.status == RepositoryStatus.COMPLETED
    assert result.successful_count == 5


def test_missing_metadata(storage):

    assert storage.get_metadata("missing") is None


def test_save_and_get_document(storage, document):

    storage.save_document(
        "test-repo-123",
        document,
    )

    result = storage.get_document(
        "test-repo-123",
        document.file_path,
    )

    assert result is not None
    assert result == document


def test_missing_document(storage):

    assert storage.get_document(
        "missing",
        "main.py",
    ) is None


def test_list_documents(storage, document):

    storage.save_document(
        "test-repo-123",
        document,
    )

    second_document = RepositoryDocument(
        file_path="src/utils.py",
        size=10,
        content="print(1)",
    )

    storage.save_document(
        "test-repo-123",
        second_document,
    )

    documents = storage.list_documents(
        "test-repo-123"
    )

    assert len(documents) == 2
    assert documents[0].file_path == "src/main.py"
    assert documents[1].file_path == "src/utils.py"


def test_list_missing_repository(storage):

    assert storage.list_documents("missing") == []


def test_delete_repository(
    storage,
    metadata,
    document,
):

    storage.save_metadata(metadata)

    storage.save_document(
        metadata.repository_id,
        document,
    )

    storage.delete_repository(
        metadata.repository_id
    )

    assert storage.get_metadata(
        metadata.repository_id
    ) is None

    assert storage.list_documents(
        metadata.repository_id
    ) == []


def test_storage_persists_after_restart(
    tmp_path,
    metadata,
    document,
):

    root = tmp_path / "repositories"

    first_storage = LocalRepositoryStorage(root)

    first_storage.save_metadata(metadata)

    first_storage.save_document(
        metadata.repository_id,
        document,
    )

    second_storage = LocalRepositoryStorage(root)

    assert second_storage.get_metadata(
        metadata.repository_id
    ) == metadata

    assert second_storage.get_document(
        metadata.repository_id,
        document.file_path,
    ) == document


def test_repository_isolation(storage, document):

    storage.save_document(
        "repository-one",
        document,
    )

    assert storage.get_document(
        "repository-two",
        document.file_path,
    ) is None

    assert storage.list_documents(
        "repository-two"
    ) == []


def test_path_traversal_is_contained(
    storage,
    document,
    tmp_path,
):

    repository_id = "../../outside"

    storage.save_document(
        repository_id,
        document,
    )

    result = storage.get_document(
        repository_id,
        document.file_path,
    )

    assert result == document
    assert not (tmp_path / "outside").exists()

    document_path = storage._document_path(
        repository_id,
        document.file_path,
    )

    assert document_path.resolve().is_relative_to(
        storage.root_dir
    )


def test_empty_storage_key_rejected(storage):

    with pytest.raises(ValueError):
        storage.get_metadata("")

def test_document_provenance_preserved(
    storage,
    document,
):

    storage.save_document(
        "test-repo-123",
        document,
    )

    result = storage.get_document(
        "test-repo-123",
        document.file_path,
    )

    assert result is not None
    assert result.repository == "test/repo"
    assert result.branch == "main"