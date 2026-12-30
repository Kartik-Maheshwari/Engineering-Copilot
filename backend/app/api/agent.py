import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)

from app.agents.orchestrator import AgentOrchestrator

from app.api.repositories import (
    enforce_rate_limit,
    require_repository,
)

from app.dependencies.agent import get_agent_orchestrator

from app.models.agent import AgentState

from app.models.agent_api import (
    AgentRunRequest,
    AgentRunResponse,
)

from app.models.repository import RepositoryStatus


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/agent",
    tags=["Agent"],
)


@router.post(
    "/run",
    response_model=AgentRunResponse,
)
def run_agent(
    body: AgentRunRequest,
    request: Request,
    orchestrator: AgentOrchestrator = Depends(
        get_agent_orchestrator
    ),
):

    try:

        # Validate repository existence.
        metadata = require_repository(
            body.repository_id
        )

        # Allow only indexed repositories.
        if metadata.status not in {
            RepositoryStatus.COMPLETED,
            RepositoryStatus.PARTIAL,
        }:
            raise HTTPException(
                status_code=409,
                detail="Repository is not ready.",
            )

        # Apply existing rate limiting.
        enforce_rate_limit(request)

        # Create a fresh state for each request.
        state = AgentState(
            repository_id=body.repository_id,
            query=body.query,
            max_steps=body.max_steps,
        )

        # Execute the agent.
        result = orchestrator.run(state)

        return AgentRunResponse(
            repository_id=result.repository_id,
            query=result.query,
            status=result.status,
            max_steps=result.max_steps,
            steps=result.steps,
            final_answer=result.final_answer,
            error=result.error,
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Agent execution failed for repository: %s",
            body.repository_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Agent execution failed.",
        )