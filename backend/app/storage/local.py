import hashlib
import os
import shutil
import tempfile

from pathlib import Path

from app.models.repository import (
    RepositoryDocument,
    RepositoryMetadata,
)
from app.storage.base import RepositoryStorage


class LocalRepositoryStorage(RepositoryStorage):

    def __init__(self, root_dir: str | Path):
        self.root_dir = Path(root_dir).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _hash_key(value: str) -> str:
        if not value:
            raise ValueError("Storage key cannot be empty.")

        return hashlib.sha256(
            value.encode("utf-8")
        ).hexdigest()

    def _repository_dir(
        self,
        repository_id: str,
    ) -> Path:
        return self.root_dir / self._hash_key(repository_id)

    def _metadata_path(
        self,
        repository_id: str,
    ) -> Path:
        return self._repository_dir(repository_id) / "metadata.json"

    def _document_path(
        self,
        repository_id: str,
        file_path: str,
    ) -> Path:
        document_key = self._hash_key(file_path)

        return (
            self._repository_dir(repository_id)
            / "documents"
            / f"{document_key}.json"
        )

    @staticmethod
    def _atomic_write(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                delete=False,
            ) as temp_file:

                temporary_path = Path(temp_file.name)
                temp_file.write(content)

            os.replace(temporary_path, path)

        finally:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink()

    def save_metadata(
        self,
        metadata: RepositoryMetadata,
    ) -> None:

        path = self._metadata_path(metadata.repository_id)

        self._atomic_write(
            path,
            metadata.model_dump_json(indent=2),
        )

    def get_metadata(
        self,
        repository_id: str,
    ) -> RepositoryMetadata | None:

        path = self._metadata_path(repository_id)

        if not path.exists():
            return None

        return RepositoryMetadata.model_validate_json(
            path.read_text(encoding="utf-8")
        )

    def save_document(
        self,
        repository_id: str,
        document: RepositoryDocument,
    ) -> None:

        path = self._document_path(
            repository_id,
            document.file_path,
        )

        self._atomic_write(
            path,
            document.model_dump_json(indent=2),
        )

    def get_document(
        self,
        repository_id: str,
        file_path: str,
    ) -> RepositoryDocument | None:

        path = self._document_path(
            repository_id,
            file_path,
        )

        if not path.exists():
            return None

        return RepositoryDocument.model_validate_json(
            path.read_text(encoding="utf-8")
        )

    def list_documents(
        self,
        repository_id: str,
    ) -> list[RepositoryDocument]:

        directory = (
            self._repository_dir(repository_id)
            / "documents"
        )

        if not directory.exists():
            return []

        documents = []

        for path in sorted(directory.glob("*.json")):

            document = RepositoryDocument.model_validate_json(
                path.read_text(encoding="utf-8")
            )

            documents.append(document)

        return sorted(
            documents,
            key=lambda document: document.file_path,
        )

    def delete_repository(
        self,
        repository_id: str,
    ) -> None:

        directory = self._repository_dir(repository_id)

        if directory.exists():
            shutil.rmtree(directory)