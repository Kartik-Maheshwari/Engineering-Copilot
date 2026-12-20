from unittest.mock import patch

from app.services.github_service import GitHubRepositoryService

service = GitHubRepositoryService()

REPO_URL = "https://github.com/example/project"

MOCK_TREE = {
    "repository": "example/project",
    "branch": "main",
    "truncated": False,
    "files": [
        {"path": "app.py", "size": 100},
        {"path": "config.py", "size": 100},
    ],
}

MOCK_FILTER = {
    "total_files": 2,
    "included_count": 2,
    "excluded_count": 0,
    "included_files": MOCK_TREE["files"],
}

def mock_extract_file(repo_url, tree, file_info):
    path = file_info["path"]

    if path == "config.py":
        content = 'password = "fake_test_password"'
    else:
        content = "def add(a, b):\n    return a + b"

    return {
        "repository": tree["repository"],
        "branch": tree["branch"],
        "file_path": path,
        "file_name": path,
        "size": len(content),
        "sha": "test-sha",
        "content": content,
    }

def test_sensitive_file_is_skipped():
    with (
        patch.object(
            service,
            "get_repository_tree",
            return_value=MOCK_TREE,
        ),
        patch(
            "app.services.github_service.filter_repository_files",
            return_value=MOCK_FILTER,
        ),
        patch.object(
            service,
            "_extract_file_content",
            side_effect=mock_extract_file,
        ),
    ):
        result = service.ingest_repository(REPO_URL)

    assert result["successful_count"] == 1
    assert result["sensitive_count"] == 1
    assert result["failed_count"] == 0
    assert result["remaining_count"] == 0
    assert result["complete"] is False

    assert result["documents"][0]["file_path"] == "app.py"

    sensitive_file = result["sensitive_files"][0]

    assert sensitive_file["file_path"] == "config.py"

    assert sensitive_file["findings"][0] == {
        "secret_type": "HARDCODED_PASSWORD",
        "line_number": 1,
    }

def test_secret_value_not_exposed():
    with (
        patch.object(
            service,
            "get_repository_tree",
            return_value=MOCK_TREE,
        ),
        patch(
            "app.services.github_service.filter_repository_files",
            return_value=MOCK_FILTER,
        ),
        patch.object(
            service,
            "_extract_file_content",
            side_effect=mock_extract_file,
        ),
    ):
        result = service.ingest_repository(REPO_URL)

    assert "fake_test_password" not in str(result)

def test_clean_repository_ingestion():
    def clean_extract(repo_url, tree, file_info):
        return {
            "file_path": file_info["path"],
            "content": "def hello():\n    return 42",
        }

    with (
        patch.object(
            service,
            "get_repository_tree",
            return_value=MOCK_TREE,
        ),
        patch(
            "app.services.github_service.filter_repository_files",
            return_value=MOCK_FILTER,
        ),
        patch.object(
            service,
            "_extract_file_content",
            side_effect=clean_extract,
        ),
    ):
        result = service.ingest_repository(REPO_URL)

    assert result["successful_count"] == 2
    assert result["sensitive_count"] == 0
    assert result["failed_count"] == 0
    assert result["remaining_count"] == 0
    assert result["complete"] is True
    assert result["sensitive_files"] == []

def test_upstream_failure_stops_ingestion():
    with (
        patch.object(
            service,
            "get_repository_tree",
            return_value=MOCK_TREE,
        ),
        patch(
            "app.services.github_service.filter_repository_files",
            return_value=MOCK_FILTER,
        ),
        patch.object(
            service,
            "_extract_file_content",
            side_effect=RuntimeError("GitHub rate limited."),
        ),
    ):
        result = service.ingest_repository(REPO_URL)

    assert result["successful_count"] == 0
    assert result["failed_count"] == 1
    assert result["sensitive_count"] == 0
    assert result["remaining_count"] == 1
    assert result["complete"] is False