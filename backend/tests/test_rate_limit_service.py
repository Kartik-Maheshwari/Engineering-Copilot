
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from app.services.rate_limit_service import (
    RateLimitExceeded,
    RateLimitService,
    RateLimitStorageError,
)


@pytest.fixture
def mock_dynamodb():
    from types import SimpleNamespace

    test_settings = SimpleNamespace(
        aws_region="ap-south-1",
        rate_limit_table="test-usage-table",
        rate_limit_hash_secret="test-secret-for-unit-tests",
        anonymous_daily_limit=5,
    )

    with (
        patch(
            "app.services.rate_limit_service.get_settings",
            return_value=test_settings,
        ),
        patch(
            "app.services.rate_limit_service.boto3.resource"
        ) as mock_resource,
    ):
        mock_table = MagicMock()
        mock_resource.return_value.Table.return_value = mock_table

        service = RateLimitService()

        yield service, mock_table


def test_consume_request_success(mock_dynamodb):
    service, mock_table = mock_dynamodb

    mock_table.update_item.return_value = {
        "Attributes": {"request_count": 1}
    }

    count = service.consume_request("127.0.0.1")

    assert count == 1
    mock_table.update_item.assert_called_once()

    call_args = mock_table.update_item.call_args.kwargs

    assert len(call_args["Key"]["client_key"]) == 64
    assert call_args["Key"]["usage_date"]
    assert call_args["ReturnValues"] == "UPDATED_NEW"


def test_client_ip_is_hashed(mock_dynamodb):
    service, _ = mock_dynamodb

    hashed_ip = service._hash_client_ip("127.0.0.1")

    assert hashed_ip != "127.0.0.1"
    assert len(hashed_ip) == 64


def test_missing_client_ip_raises_error(mock_dynamodb):
    service, mock_table = mock_dynamodb

    with pytest.raises(ValueError):
        service.consume_request("")

    mock_table.update_item.assert_not_called()


def test_daily_limit_exceeded(mock_dynamodb):
    service, mock_table = mock_dynamodb

    mock_table.update_item.side_effect = ClientError(
        {
            "Error": {
                "Code": "ConditionalCheckFailedException",
                "Message": "Condition not met",
            }
        },
        "UpdateItem",
    )

    with pytest.raises(RateLimitExceeded):
        service.consume_request("127.0.0.1")


def test_dynamodb_failure_raises_storage_error(mock_dynamodb):
    service, mock_table = mock_dynamodb

    mock_table.update_item.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDeniedException",
                "Message": "Access denied",
            }
        },
        "UpdateItem",
    )

    with pytest.raises(RateLimitStorageError):
        service.consume_request("127.0.0.1")
