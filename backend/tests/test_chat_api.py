
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.rate_limit_service import (
    RateLimitExceeded,
    RateLimitStorageError,
)


client = TestClient(app)


@pytest.fixture
def mock_settings():
    return SimpleNamespace(rate_limit_enabled=True)


def test_chat_success(mock_settings):
    with (
        patch("app.api.chat.get_settings", return_value=mock_settings),
        patch("app.api.chat.RateLimitService") as mock_rate_limit,
        patch("app.api.chat.ChatService") as mock_chat,
    ):
        mock_chat.return_value.chat.return_value = "Test AI response"

        response = client.post(
            "/api/chat",
            json={"message": "Explain Python decorators"},
        )

        assert response.status_code == 200
        assert response.json() == {"answer": "Test AI response"}

        mock_rate_limit.return_value.consume_request.assert_called_once_with(
            "testclient"
        )
        mock_chat.return_value.chat.assert_called_once_with(
            "Explain Python decorators"
        )


def test_daily_limit_returns_429(mock_settings):
    with (
        patch("app.api.chat.get_settings", return_value=mock_settings),
        patch("app.api.chat.RateLimitService") as mock_rate_limit,
        patch("app.api.chat.ChatService") as mock_chat,
    ):
        mock_rate_limit.return_value.consume_request.side_effect = (
            RateLimitExceeded("Daily request limit exceeded.")
        )

        response = client.post(
            "/api/chat",
            json={"message": "Hello"},
        )

        assert response.status_code == 429
        mock_chat.assert_not_called()


def test_storage_failure_returns_503(mock_settings):
    with (
        patch("app.api.chat.get_settings", return_value=mock_settings),
        patch("app.api.chat.RateLimitService") as mock_rate_limit,
        patch("app.api.chat.ChatService") as mock_chat,
    ):
        mock_rate_limit.return_value.consume_request.side_effect = (
            RateLimitStorageError("Storage unavailable.")
        )

        response = client.post(
            "/api/chat",
            json={"message": "Hello"},
        )

        assert response.status_code == 503
        mock_chat.assert_not_called()


def test_rate_limiting_disabled(mock_settings):
    mock_settings.rate_limit_enabled = False

    with (
        patch("app.api.chat.get_settings", return_value=mock_settings),
        patch("app.api.chat.RateLimitService") as mock_rate_limit,
        patch("app.api.chat.ChatService") as mock_chat,
    ):
        mock_chat.return_value.chat.return_value = "Test AI response"

        response = client.post(
            "/api/chat",
            json={"message": "Hello"},
        )

        assert response.status_code == 200
        mock_rate_limit.assert_not_called()
        mock_chat.return_value.chat.assert_called_once_with("Hello")
