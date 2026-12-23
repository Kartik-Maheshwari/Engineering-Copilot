from app.config.settings import Settings
from app.storage.base import RepositoryStorage
from app.storage.local import LocalRepositoryStorage
from app.storage.s3 import S3RepositoryStorage

def create_repository_storage(
    settings: Settings,
) -> RepositoryStorage:

    if settings.repository_storage_type == "local":

        return LocalRepositoryStorage(
            root_dir=settings.repository_storage_dir
        )

    if settings.repository_storage_type == "s3":

        if not settings.repository_s3_bucket:
            raise ValueError(
                "Repository S3 bucket must be configured."
            )

        return S3RepositoryStorage(
            bucket_name=settings.repository_s3_bucket,
            region_name=settings.aws_region,
        )

    raise ValueError(
        f"Unsupported repository storage type: "
        f"{settings.repository_storage_type}"
    )