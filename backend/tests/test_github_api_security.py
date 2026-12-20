from types import SimpleNamespace

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import github
from app.services.github_service import (
    GitHubRepositoryService,
)


@pytest.fixture
def client(monkeypatch):

    monkeypatch.setattr(
        github,
        "get_settings",
        lambda: SimpleNamespace(
            github_integration_enabled=True
        ),
    )

    app = FastAPI()
    app.include_router(github.router)

    return TestClient(app)


@pytest.fixture
def mock_repository(monkeypatch):

    tree = {
        "repository": "test/repo",
        "branch": "main",
        "truncated": False,
        "files": [
            {
                "path": "src/config.py",
                "size": 100,
            }
        ],
    }

    monkeypatch.setattr(
        GitHubRepositoryService,
        "get_repository_tree",
        lambda self, repo_url: tree,
    )

    return tree


def test_clean_file_accessible(
    client,
    mock_repository,
    monkeypatch,
):

    def mock_extract(self, repo_url, tree, file_info):
        return {
            "repository": "test/repo",
            "branch": "main",
            "file_path": "src/config.py",
            "content": "print('Hello World')",
        }

    monkeypatch.setattr(
        GitHubRepositoryService,
        "_extract_file_content",
        mock_extract,
    )

    response = client.post(
        "/api/github/repository/file",
        json={
            "repo_url": "https://github.com/test/repo",
            "file_path": "src/config.py",
        },
    )

    assert response.status_code == 200
    assert response.json()["content"] == "print('Hello World')"


def test_sensitive_file_blocked(
    client,
    mock_repository,
    monkeypatch,
):

    secret = "example_password_123"

    def mock_extract(self, repo_url, tree, file_info):
        return {
            "repository": "test/repo",
            "branch": "main",
            "file_path": "src/config.py",
            "content": f'password = "{secret}"',
        }

    monkeypatch.setattr(
        GitHubRepositoryService,
        "_extract_file_content",
        mock_extract,
    )

    response = client.post(
        "/api/github/repository/file",
        json={
            "repo_url": "https://github.com/test/repo",
            "file_path": "src/config.py",
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == (
        "File blocked because potential secrets were detected."
    )

    assert secret not in response.text


def test_invalid_file_path_blocked(client):

    response = client.post(
        "/api/github/repository/file",
        json={
            "repo_url": "https://github.com/test/repo",
            "file_path": "../config.py",
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == "Invalid file path."


def test_github_integration_disabled(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        github,
        "get_settings",
        lambda: SimpleNamespace(
            github_integration_enabled=False
        ),
    )

    response = client.post(
        "/api/github/repository/file",
        json={
            "repo_url": "https://github.com/test/repo",
            "file_path": "src/config.py",
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == (
        "GitHub integration is currently disabled."
    )