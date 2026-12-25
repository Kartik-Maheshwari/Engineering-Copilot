from fastapi import APIRouter, HTTPException, Request

from app.config.settings import get_settings

from app.dependencies.repository import (
    get_repository_storage,
    get_vector_store,
    get_workflow_service,
    get_repository_qa_service,
)

from app.models.repository import (
    RepositoryMetadata,
    RepositoryStatus,
)

from app.models.repository_api import (
    RepositoryCreateRequest,
    RepositoryQuestionRequest,
    RepositoryDeleteResponse,
)

from app.models.repository_workflow import (
    RepositoryWorkflowResult,
)

from app.models.repository_qa import (
    RepositoryQAResponse,
)

from app.services.rate_limit_service import (
    RateLimitExceeded,
    RateLimitService,
    RateLimitStorageError,
)

router = APIRouter(
    prefix="/api/repositories",
    tags=["Repositories"],
)

def enforce_rate_limit(request: Request) -> None:

    settings = get_settings()

    if not settings.rate_limit_enabled:
        return

    client_ip = (
        request.client.host
        if request.client
        else None
    )

    if not client_ip:
        raise HTTPException(
            status_code=503,
            detail="Request limit service is unavailable.",
        )

    try:
        RateLimitService().consume_request(client_ip)

    except RateLimitExceeded:
        raise HTTPException(
            status_code=429,
            detail="Daily request limit exceeded.",
        )

    except RateLimitStorageError:
        raise HTTPException(
            status_code=503,
            detail="Request limit service is unavailable.",
        )

def require_github_integration() -> None:

    if not get_settings().github_integration_enabled:

        raise HTTPException(
            status_code=403,
            detail="GitHub integration is currently disabled.",
        )

def require_repository(
    repository_id: str,
) -> RepositoryMetadata:

    metadata = get_repository_storage().get_metadata(
        repository_id
    )

    if metadata is None:

        raise HTTPException(
            status_code=404,
            detail="Repository not found.",
        )

    return metadata

@router.post(
    "",
    response_model=RepositoryWorkflowResult,
    status_code=201,
)
def create_repository(
    body: RepositoryCreateRequest,
    request: Request,
):

    require_github_integration()
    enforce_rate_limit(request)

    try:
        service = get_workflow_service()

        return service.process_repository(
            repo_url=body.repo_url,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Repository processing failed.",
        )

@router.get(
    "/{repository_id}",
    response_model=RepositoryMetadata,
)
def get_repository(repository_id: str):

    try:
        return require_repository(repository_id)

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve repository.",
        )

@router.post(
    "/{repository_id}/questions",
    response_model=RepositoryQAResponse,
)
def ask_repository_question(
    repository_id: str,
    body: RepositoryQuestionRequest,
    request: Request,
):

    try:
        metadata = require_repository(repository_id)

        if metadata.status not in {
            RepositoryStatus.COMPLETED,
            RepositoryStatus.PARTIAL,
        }:
            raise HTTPException(
                status_code=409,
                detail="Repository is not ready.",
            )

        enforce_rate_limit(request)

        service = get_repository_qa_service()

        return service.answer_question(
            repository_id=repository_id,
            question=body.question,
            top_k=body.top_k,
        )

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Repository question answering failed.",
        )

@router.delete(
    "/{repository_id}",
    response_model=RepositoryDeleteResponse,
)
def delete_repository(repository_id: str):

    try:
        require_repository(repository_id)

        vector_store = get_vector_store()
        storage = get_repository_storage()

        # Delete vectors before deleting repository data.
        vector_store.delete_repository(
            repository_id
        )

        storage.delete_repository(
            repository_id
        )

        return RepositoryDeleteResponse(
            repository_id=repository_id,
            deleted=True,
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Repository deletion failed.",
        )