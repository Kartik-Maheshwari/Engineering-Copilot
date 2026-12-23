from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from app.config.settings import Settings
from app.storage.factory import create_repository_storage
from app.storage.local import LocalRepositoryStorage
from app.storage.s3 import S3RepositoryStorage

def make_settings(**overrides):
    return Settings(
        _env_file=None,
        gemini_api_key="test-key",
        rate_limit_hash_secret="test-secret",
        **overrides,
    )

def test_create_local_storage(tmp_path):
    settings = make_settings(
        repository_storage_type="local",
        repository_storage_dir=str(tmp_path),
    )

    storage = create_repository_storage(settings)

    assert isinstance(storage, LocalRepositoryStorage)
    assert storage.root_dir == tmp_path.resolve()

@patch("app.storage.s3.boto3.client")
def test_create_s3_storage(mock_boto_client):
    mock_boto_client.return_value = MagicMock()

    settings = make_settings(
        repository_storage_type="s3",
        repository_s3_bucket="test-repository-bucket",
        aws_region="ap-south-1",
    )

    storage = create_repository_storage(settings)

    assert isinstance(storage, S3RepositoryStorage)
    assert storage.bucket_name == "test-repository-bucket"

    mock_boto_client.assert_called_once_with(
        "s3",
        region_name="ap-south-1",
    )

def test_s3_storage_requires_bucket():
    settings = make_settings(
        repository_storage_type="s3",
        repository_s3_bucket=None,
    )

    with pytest.raises(
        ValueError,
        match="Repository S3 bucket must be configured",
    ):
        create_repository_storage(settings)

def test_invalid_storage_type():
    with pytest.raises(ValidationError):
        make_settings(
            repository_storage_type="invalid",
        )

def test_default_storage_type():
    settings = make_settings()

    assert settings.repository_storage_type == "local"