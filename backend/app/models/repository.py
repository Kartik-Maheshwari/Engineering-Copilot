from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class RepositoryStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class RepositoryDocument(BaseModel):
    repository: str | None = None
    branch: str | None = None
    file_path: str
    file_name: str | None = None
    size: int = Field(ge=0)
    sha: str | None = None
    content: str


class RepositoryMetadata(BaseModel):
    repository_id: str
    repository: str
    repo_url: str
    branch: str

    status: RepositoryStatus = RepositoryStatus.PENDING

    total_files: int = Field(default=0, ge=0)
    eligible_files: int = Field(default=0, ge=0)
    excluded_files: int = Field(default=0, ge=0)
    successful_count: int = Field(default=0, ge=0)
    failed_count: int = Field(default=0, ge=0)
    sensitive_count: int = Field(default=0, ge=0)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )