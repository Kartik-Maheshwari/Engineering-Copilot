
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config.settings import get_settings
from app.services.github_service import (
    GitHubRepositoryService,
    SensitiveFileError,
)

from app.models.repository import RepositoryMetadata

from app.services.repository_persistence_service import (
    RepositoryPersistenceService,
)

from app.storage.local import LocalRepositoryStorage

router = APIRouter(prefix="/api/github")

class GitHubRepositoryRequest(BaseModel):
    repo_url: str = Field(min_length=1, max_length=500)

class GitHubFileRequest(BaseModel):
    repo_url: str = Field(min_length=1, max_length=500)
    file_path: str = Field(min_length=1, max_length=1000)

@router.post("/repository")
def get_repository(
    repository_request: GitHubRepositoryRequest,
):
    settings = get_settings()

    if not settings.github_integration_enabled:
        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

    service = GitHubRepositoryService()

    try:
        return service.get_repository(repository_request.repo_url)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        )

@router.post("/repository/tree")
def get_repository_tree(
    repository_request: GitHubRepositoryRequest,
):
    settings = get_settings()

    if not settings.github_integration_enabled:
        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

    service = GitHubRepositoryService()

    try:
        return service.get_repository_tree(
            repository_request.repo_url
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        )
    
@router.post("/repository/filter")
def get_filtered_repository(
    repository_request: GitHubRepositoryRequest,
):
    settings = get_settings()

    if not settings.github_integration_enabled:
        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

    service = GitHubRepositoryService()

    try:
        return service.get_filtered_repository(
            repository_request.repo_url
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        )
    
@router.post("/repository/file")
def get_repository_file(
    file_request: GitHubFileRequest,
):
    settings = get_settings()

    if not settings.github_integration_enabled:
        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

    service = GitHubRepositoryService()

    try:
        return service.get_file_content(
            repo_url=file_request.repo_url,
            file_path=file_request.file_path,
        )

    except SensitiveFileError:
        raise HTTPException(
            status_code=403,
            detail="File blocked because potential secrets were detected.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        )
   
@router.post("/repository/ingest")
def ingest_repository(
    repository_request: GitHubRepositoryRequest,
):
    settings = get_settings()

    if not settings.github_integration_enabled:
        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

    service = GitHubRepositoryService()

    try:
        return service.ingest_repository(
            repo_url=repository_request.repo_url
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        )

@router.post(
    "/repository/store",
    response_model=RepositoryMetadata,
)
def store_repository(
    repository_request: GitHubRepositoryRequest,
):
    settings = get_settings()

    if not settings.github_integration_enabled:
        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

    try:
        github_service = GitHubRepositoryService()

        storage = LocalRepositoryStorage(
            root_dir=settings.repository_storage_dir
        )

        persistence_service = RepositoryPersistenceService(
            github_service=github_service,
            storage=storage,
        )

        return persistence_service.ingest_and_store(
            repo_url=repository_request.repo_url
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Unable to ingest the GitHub repository.",
        )

    except OSError:
        raise HTTPException(
            status_code=500,
            detail="Unable to persist repository data.",
        )