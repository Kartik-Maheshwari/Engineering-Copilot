
import hashlib
import hmac
import time
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

from app.config.settings import get_settings


class RateLimitExceeded(Exception):
    """Raised when a client exceeds the daily request limit."""


class RateLimitStorageError(Exception):
    """Raised when the usage store cannot enforce the limit."""


class RateLimitService:

    def __init__(self):
        self.settings = get_settings()

        self.table = boto3.resource(
            "dynamodb",
            region_name=self.settings.aws_region,
        ).Table(self.settings.rate_limit_table)

    def _hash_client_ip(self, client_ip: str) -> str:
        secret = self.settings.rate_limit_hash_secret.encode("utf-8")

        return hmac.new(
            secret,
            client_ip.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def consume_request(self, client_ip: str) -> int:
        if not client_ip:
            raise ValueError("Client IP is required.")

        client_key = self._hash_client_ip(client_ip)

        usage_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        expires_at = int(time.time()) + (35 * 24 * 60 * 60)

        try:
            response = self.table.update_item(
                Key={
                    "client_key": client_key,
                    "usage_date": usage_date,
                },
                UpdateExpression=(
                    "SET expires_at = if_not_exists(expires_at, :expiry) "
                    "ADD request_count :increment"
                ),
                ConditionExpression=(
                    "attribute_not_exists(request_count) "
                    "OR request_count < :limit"
                ),
                ExpressionAttributeValues={
                    ":expiry": expires_at,
                    ":increment": 1,
                    ":limit": self.settings.anonymous_daily_limit,
                },
                ReturnValues="UPDATED_NEW",
            )

            return int(response["Attributes"]["request_count"])

        except ClientError as exc:
            error_code = exc.response.get(
                "Error", {}
            ).get("Code")

            if error_code == "ConditionalCheckFailedException":
                raise RateLimitExceeded(
                    "Daily request limit exceeded."
                ) from exc

            raise RateLimitStorageError(
                "Unable to update request usage."
            ) from exc
