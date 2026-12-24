import hashlib

import boto3
from botocore.exceptions import ClientError

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
)
from app.storage.base import RepositoryStorage
from app.models.chunk import CodeChunk


class S3RepositoryStorage(RepositoryStorage):

    def __init__(
        self,
        bucket_name: str,
        region_name: str = "ap-south-1",
        s3_client=None,
    ):
        self.bucket_name = bucket_name

        self.s3 = s3_client or boto3.client(
            "s3",
            region_name=region_name,
        )

    @staticmethod
    def _hash_key(value: str) -> str:
        if not value:
            raise ValueError("Storage key cannot be empty.")

        return hashlib.sha256(
            value.encode("utf-8")
        ).hexdigest()

    def _repository_prefix(
        self,
        repository_id: str,
    ) -> str:
        return (
            f"repositories/"
            f"{self._hash_key(repository_id)}/"
        )

    def _metadata_key(
        self,
        repository_id: str,
    ) -> str:
        return (
            f"{self._repository_prefix(repository_id)}"
            "metadata.json"
        )

    def _document_key(
        self,
        repository_id: str,
        file_path: str,
    ) -> str:
        return (
            f"{self._repository_prefix(repository_id)}"
            f"documents/{self._hash_key(file_path)}.json"
        )

    def _chunk_key(
        self,
        repository_id: str,
        chunk_id: str,
    ) -> str:
        return (
            f"{self._repository_prefix(repository_id)}"
            f"chunks/{self._hash_key(chunk_id)}.json"
        )

    def _save_object(
        self,
        key: str,
        content: str,
    ) -> None:
        self.s3.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=content.encode("utf-8"),
            ContentType="application/json",
        )

    def _get_object(
        self,
        key: str,
    ) -> str | None:
        try:
            response = self.s3.get_object(
                Bucket=self.bucket_name,
                Key=key,
            )

            return response["Body"].read().decode("utf-8")

        except ClientError as exc:
            error_code = exc.response["Error"]["Code"]

            if error_code in ("NoSuchKey", "404", "NotFound"):
                return None

            raise

    def save_metadata(
        self,
        metadata: RepositoryMetadata,
    ) -> None:
        self._save_object(
            self._metadata_key(metadata.repository_id),
            metadata.model_dump_json(indent=2),
        )

    def get_metadata(
        self,
        repository_id: str,
    ) -> RepositoryMetadata | None:
        content = self._get_object(
            self._metadata_key(repository_id)
        )

        if content is None:
            return None

        return RepositoryMetadata.model_validate_json(content)

    def save_document(
        self,
        repository_id: str,
        document: RepositoryDocument,
    ) -> None:
        self._save_object(
            self._document_key(
                repository_id,
                document.file_path,
            ),
            document.model_dump_json(indent=2),
        )

    def get_document(
        self,
        repository_id: str,
        file_path: str,
    ) -> RepositoryDocument | None:
        content = self._get_object(
            self._document_key(repository_id, file_path)
        )

        if content is None:
            return None

        return RepositoryDocument.model_validate_json(content)

    def list_documents(
        self,
        repository_id: str,
    ) -> list[RepositoryDocument]:
        prefix = (
            f"{self._repository_prefix(repository_id)}"
            "documents/"
        )

        paginator = self.s3.get_paginator("list_objects_v2")

        documents = []

        for page in paginator.paginate(
            Bucket=self.bucket_name,
            Prefix=prefix,
        ):
            for obj in page.get("Contents", []):
                content = self._get_object(obj["Key"])

                if content is not None:
                    documents.append(
                        RepositoryDocument.model_validate_json(
                            content
                        )
                    )

        return sorted(
            documents,
            key=lambda document: document.file_path,
        )

    def save_chunk(
        self,
        repository_id: str,
        chunk: CodeChunk,
    ) -> None:
        self._save_object(
            self._chunk_key(
                repository_id,
                chunk.chunk_id,
            ),
            chunk.model_dump_json(indent=2),
        )

    def get_chunk(
        self,
        repository_id: str,
        chunk_id: str,
    ) -> CodeChunk | None:
        content = self._get_object(
            self._chunk_key(repository_id, chunk_id)
        )

        if content is None:
            return None

        return CodeChunk.model_validate_json(content)

    def list_chunks(
        self,
        repository_id: str,
    ) -> list[CodeChunk]:
        prefix = (
            f"{self._repository_prefix(repository_id)}"
            "chunks/"
        )

        paginator = self.s3.get_paginator("list_objects_v2")

        chunks = []

        for page in paginator.paginate(
            Bucket=self.bucket_name,
            Prefix=prefix,
        ):
            for obj in page.get("Contents", []):
                content = self._get_object(obj["Key"])

                if content is not None:
                    chunks.append(
                        CodeChunk.model_validate_json(content)
                    )

        return sorted(
            chunks,
            key=lambda chunk: (
                chunk.file_path,
                chunk.start_line,
                chunk.end_line,
                chunk.chunk_id,
            ),
        )

    def delete_repository(
        self,
        repository_id: str,
    ) -> None:
        prefix = self._repository_prefix(repository_id)

        paginator = self.s3.get_paginator("list_objects_v2")

        for page in paginator.paginate(
            Bucket=self.bucket_name,
            Prefix=prefix,
        ):
            objects = [
                {"Key": obj["Key"]}
                for obj in page.get("Contents", [])
            ]

            if objects:
                response = self.s3.delete_objects(
                    Bucket=self.bucket_name,
                    Delete={"Objects": objects},
                )

                if response.get("Errors"):
                    raise RuntimeError(
                        f"S3 deletion failed: {response['Errors']}"
                    )