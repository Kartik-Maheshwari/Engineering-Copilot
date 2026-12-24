from unittest.mock import Mock

import pytest

from app.models.repository import RepositoryStatus
from app.services.github_service import GitHubRepositoryService
from app.services.repository_persistence_service import (
    RepositoryPersistenceService,
)
from app.storage.local import LocalRepositoryStorage


@pytest.fixture
def storage(tmp_path):
    return LocalRepositoryStorage(
        tmp_path / "repositories"
    )


@pytest.fixture
def github_service():
    return Mock(spec=GitHubRepositoryService)


@pytest.fixture
def ingestion_result():
    return {
        "repository": "test/repo",
        "branch": "main",
        "total_files": 3,
        "eligible_files": 2,
        "excluded_files": 1,
        "successful_count": 2,
        "failed_count": 0,
        "sensitive_count": 0,
        "remaining_count": 0,
        "complete": True,
        "documents": [
            {
                "file_path": "src/main.py",
                "file_name": "main.py",
                "size": 8,
                "sha": "abc123",
                "content": "print(1)",
            },
            {
                "file_path": "src/utils.py",
                "file_name": "utils.py",
                "size": 8,
                "sha": "def456",
                "content": "print(2)",
            },
        ],
        "failures": [],
        "sensitive_files": [],
    }


def test_ingest_and_store_repository(
    storage,
    github_service,
    ingestion_result,
):

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service=github_service,
        storage=storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    assert metadata.status == RepositoryStatus.COMPLETED
    assert metadata.successful_count == 2

    stored_metadata = storage.get_metadata(
        metadata.repository_id
    )

    assert stored_metadata == metadata

    documents = storage.list_documents(
        metadata.repository_id
    )

    assert len(documents) == 2
    assert documents[0].file_path == "src/main.py"

    github_service.ingest_repository.assert_called_once_with(
        repo_url="https://github.com/test/repo"
    )


def test_partial_ingestion_is_marked_partial(
    storage,
    github_service,
    ingestion_result,
):

    ingestion_result["complete"] = False
    ingestion_result["sensitive_count"] = 1
    ingestion_result["successful_count"] = 1
    ingestion_result["documents"] = (
        ingestion_result["documents"][:1]
    )

    ingestion_result["sensitive_files"] = [
        {
            "file_path": "config.py",
            "reason": "Potential secret detected.",
        }
    ]

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    assert metadata.status == RepositoryStatus.PARTIAL
    assert metadata.sensitive_count == 1

    documents = storage.list_documents(
        metadata.repository_id
    )

    assert len(documents) == 1
    assert documents[0].file_path == "src/main.py"

    assert storage.get_document(
        metadata.repository_id,
        "config.py",
    ) is None


def test_each_ingestion_creates_new_snapshot(
    storage,
    github_service,
    ingestion_result,
):

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    first = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    second = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    assert first.repository_id != second.repository_id

    assert storage.get_metadata(
        first.repository_id
    ) is not None

    assert storage.get_metadata(
        second.repository_id
    ) is not None


def test_github_failure_does_not_store_documents(
    storage,
    github_service,
):

    github_service.ingest_repository.side_effect = (
        RuntimeError("GitHub unavailable.")
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    with pytest.raises(
        RuntimeError,
        match="GitHub unavailable",
    ):
        service.ingest_and_store(
            "https://github.com/test/repo"
        )

    assert list(storage.root_dir.iterdir()) == []


def test_storage_failure_marks_snapshot_failed(
    storage,
    github_service,
    ingestion_result,
    monkeypatch,
):

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    def fail_save_document(repository_id, document):
        raise OSError("Disk write failed.")

    monkeypatch.setattr(
        storage,
        "save_document",
        fail_save_document,
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    with pytest.raises(
        OSError,
        match="Disk write failed",
    ):
        service.ingest_and_store(
            "https://github.com/test/repo"
        )

    metadata_files = list(
        storage.root_dir.glob("*/metadata.json")
    )

    assert len(metadata_files) == 1

    from app.models.repository import RepositoryMetadata

    metadata = RepositoryMetadata.model_validate_json(
        metadata_files[0].read_text(encoding="utf-8")
    )

    assert metadata.status == RepositoryStatus.FAILED

def test_ingestion_preserves_document_provenance(
    storage,
    github_service,
    ingestion_result,
):

    for document in ingestion_result["documents"]:
        document["repository"] = "test/repo"
        document["branch"] = "main"

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    documents = storage.list_documents(
        metadata.repository_id
    )

    assert len(documents) == 2

    for document in documents:
        assert document.repository == "test/repo"
        assert document.branch == "main"

def test_ingestion_persists_chunks(
    storage,
    github_service,
    ingestion_result,
):

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    chunks = storage.list_chunks(
        metadata.repository_id
    )

    assert metadata.status == RepositoryStatus.COMPLETED
    assert len(chunks) == 2

    assert {
        chunk.file_path for chunk in chunks
    } == {
        "src/main.py",
        "src/utils.py",
    }

    for chunk in chunks:
        assert chunk.language == "python"
        assert chunk.file_type == "source"
        assert chunk.content.strip()

def test_ingestion_preserves_chunk_provenance(
    storage,
    github_service,
    ingestion_result,
):

    for document in ingestion_result["documents"]:
        document["repository"] = "test/repo"
        document["branch"] = "main"

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    chunks = storage.list_chunks(
        metadata.repository_id
    )

    assert len(chunks) == 2

    for chunk in chunks:
        assert chunk.repository == "test/repo"
        assert chunk.branch == "main"
        assert chunk.start_line >= 1
        assert chunk.end_line >= chunk.start_line

@pytest.mark.parametrize(
    "file_path, expected",
    [
        ("src/main.py", ("python", "source")),
        ("src/app.js", ("javascript", "source")),
        ("src/app.tsx", ("typescript", "source")),
        ("README.md", ("markdown", "documentation")),
        ("docs/guide.txt", ("text", "documentation")),
        ("infra/main.tf", ("terraform", "infrastructure")),
        ("config/app.yaml", ("yaml", "configuration")),
        ("config/settings.json", ("json", "configuration")),
        ("src/MAIN.PY", ("python", "source")),
        ("unknown.xyz", ("unknown", "text")),
    ],
)
def test_get_file_metadata(
    file_path,
    expected,
):

    assert (
        RepositoryPersistenceService.get_file_metadata(
            file_path
        )
        == expected
    )

def test_sensitive_files_are_not_chunked(
    storage,
    github_service,
    ingestion_result,
):

    ingestion_result["complete"] = False
    ingestion_result["successful_count"] = 1
    ingestion_result["sensitive_count"] = 1

    ingestion_result["documents"] = (
        ingestion_result["documents"][:1]
    )

    ingestion_result["sensitive_files"] = [
        {
            "file_path": "config.py",
            "reason": "Potential secret detected.",
        }
    ]

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    chunks = storage.list_chunks(
        metadata.repository_id
    )

    assert metadata.status == RepositoryStatus.PARTIAL
    assert len(chunks) == 1

    assert chunks[0].file_path == "src/main.py"

    assert all(
        chunk.file_path != "config.py"
        for chunk in chunks
    )

    assert storage.get_document(
        metadata.repository_id,
        "config.py",
    ) is None

def test_chunk_storage_failure_marks_snapshot_failed(
    storage,
    github_service,
    ingestion_result,
    monkeypatch,
):

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    def fail_save_chunk(repository_id, chunk):
        raise OSError("Chunk write failed.")

    monkeypatch.setattr(
        storage,
        "save_chunk",
        fail_save_chunk,
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    with pytest.raises(
        OSError,
        match="Chunk write failed",
    ):
        service.ingest_and_store(
            "https://github.com/test/repo"
        )

    metadata_files = list(
        storage.root_dir.glob("*/metadata.json")
    )

    assert len(metadata_files) == 1

    from app.models.repository import RepositoryMetadata

    metadata = RepositoryMetadata.model_validate_json(
        metadata_files[0].read_text(encoding="utf-8")
    )

    assert metadata.status == RepositoryStatus.FAILED

def test_partial_ingestion_retains_valid_chunks(
    storage,
    github_service,
    ingestion_result,
):

    ingestion_result["complete"] = False
    ingestion_result["failed_count"] = 1

    ingestion_result["failures"] = [
        {
            "file_path": "src/broken.py",
            "reason": "Download failed.",
        }
    ]

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    service = RepositoryPersistenceService(
        github_service,
        storage,
    )

    metadata = service.ingest_and_store(
        "https://github.com/test/repo"
    )

    chunks = storage.list_chunks(
        metadata.repository_id
    )

    assert metadata.status == RepositoryStatus.PARTIAL
    assert metadata.failed_count == 1
    assert len(chunks) == 2

    assert all(
        chunk.file_path != "src/broken.py"
        for chunk in chunks
    )

def test_chunking_failure_marks_snapshot_failed(
    storage,
    github_service,
    ingestion_result,
):

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    from app.services.code_chunking_service import (
        CodeChunkingService,
    )

    chunking_service = Mock(
        spec=CodeChunkingService
    )

    chunking_service.chunk_document.side_effect = (
        RuntimeError("Chunking failed.")
    )

    service = RepositoryPersistenceService(
        github_service=github_service,
        storage=storage,
        chunking_service=chunking_service,
    )

    with pytest.raises(
        RuntimeError,
        match="Chunking failed",
    ):
        service.ingest_and_store(
            "https://github.com/test/repo"
        )

    metadata_files = list(
        storage.root_dir.glob("*/metadata.json")
    )

    assert len(metadata_files) == 1

    from app.models.repository import RepositoryMetadata

    metadata = RepositoryMetadata.model_validate_json(
        metadata_files[0].read_text(encoding="utf-8")
    )

    assert metadata.status == RepositoryStatus.FAILED

    assert storage.list_chunks(
        metadata.repository_id
    ) == []