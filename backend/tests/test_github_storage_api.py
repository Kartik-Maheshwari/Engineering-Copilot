from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import github
from app.models.repository import RepositoryStatus
from app.storage.local import LocalRepositoryStorage


@pytest.fixture
def setup_api(tmp_path, monkeypatch):

    root = tmp_path / "repositories"

    settings = SimpleNamespace(
        github_integration_enabled=True,
        repository_storage_type="local",
        repository_storage_dir=str(root),
    )

    monkeypatch.setattr(
        github,
        "get_settings",
        lambda: settings,
    )

    github_service = Mock()

    monkeypatch.setattr(
        github,
        "GitHubRepositoryService",
        lambda: github_service,
    )

    app = FastAPI()
    app.include_router(github.router)

    return (
        TestClient(app),
        github_service,
        root,
        settings,
    )


@pytest.fixture
def ingestion_result():

    return {
        "repository": "test/repo",
        "branch": "main",
        "total_files": 2,
        "eligible_files": 1,
        "excluded_files": 1,
        "successful_count": 1,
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
            }
        ],
        "failures": [],
        "sensitive_files": [],
    }


def test_store_repository_success(
    setup_api,
    ingestion_result,
):

    client, github_service, root, _ = setup_api

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    response = client.post(
        "/api/github/repository/store",
        json={
            "repo_url": "https://github.com/test/repo"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["repository"] == "test/repo"
    assert data["status"] == "completed"
    assert data["successful_count"] == 1
    assert "documents" not in data
    assert "content" not in data

    storage = LocalRepositoryStorage(root)

    metadata = storage.get_metadata(
        data["repository_id"]
    )

    assert metadata is not None
    assert metadata.status == RepositoryStatus.COMPLETED

    document = storage.get_document(
        data["repository_id"],
        "src/main.py",
    )

    assert document is not None
    assert document.content == "print(1)"


def test_store_repository_partial(
    setup_api,
    ingestion_result,
):

    client, github_service, root, _ = setup_api

    ingestion_result["complete"] = False
    ingestion_result["eligible_files"] = 2
    ingestion_result["total_files"] = 3
    ingestion_result["sensitive_count"] = 1

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    response = client.post(
        "/api/github/repository/store",
        json={
            "repo_url": "https://github.com/test/repo"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "partial"
    assert data["sensitive_count"] == 1

    storage = LocalRepositoryStorage(root)

    documents = storage.list_documents(
        data["repository_id"]
    )

    assert len(documents) == 1


def test_store_repository_disabled(setup_api):

    client, github_service, root, settings = setup_api

    settings.github_integration_enabled = False

    response = client.post(
        "/api/github/repository/store",
        json={
            "repo_url": "https://github.com/test/repo"
        },
    )

    assert response.status_code == 403

    github_service.ingest_repository.assert_not_called()

    assert not root.exists()


def test_store_repository_invalid_url(setup_api):

    client, github_service, root, _ = setup_api

    github_service.ingest_repository.side_effect = (
        ValueError("Invalid GitHub repository URL.")
    )

    response = client.post(
        "/api/github/repository/store",
        json={
            "repo_url": "invalid-url"
        },
    )

    assert response.status_code == 400

    storage = LocalRepositoryStorage(root)

    assert list(storage.root_dir.iterdir()) == []


def test_store_repository_upstream_failure(setup_api):

    client, github_service, _, _ = setup_api

    github_service.ingest_repository.side_effect = (
        RuntimeError("GitHub unavailable.")
    )

    response = client.post(
        "/api/github/repository/store",
        json={
            "repo_url": "https://github.com/test/repo"
        },
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Unable to ingest the GitHub repository."
    )


def test_store_repository_storage_failure(
    setup_api,
    ingestion_result,
    monkeypatch,
):

    client, github_service, _, _ = setup_api

    github_service.ingest_repository.return_value = (
        ingestion_result
    )

    def fail_storage(self, repo_url):
        raise OSError("Disk write failed.")

    monkeypatch.setattr(
        github.RepositoryPersistenceService,
        "ingest_and_store",
        fail_storage,
    )

    response = client.post(
        "/api/github/repository/store",
        json={
            "repo_url": "https://github.com/test/repo"
        },
    )

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "Unable to persist repository data."
    )