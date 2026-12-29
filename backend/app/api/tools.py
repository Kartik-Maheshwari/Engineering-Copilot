import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError

from app.api.repositories import (
    enforce_rate_limit,
    require_repository,
)

from app.dependencies.tools import get_tool_registry

from app.models.repository import RepositoryStatus

from app.tools.registry import ToolRegistry


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/tools",
    tags=["Developer Tools"],
)


@router.get("")
def list_tools(
    registry: ToolRegistry = Depends(get_tool_registry),
):

    return {
        "tools": registry.list_tools(),
        "count": len(registry.list_tools()),
    }


@router.get("/schemas")
def get_tool_schemas(
    registry: ToolRegistry = Depends(get_tool_registry),
):

    return {
        "tools": registry.get_schemas(),
    }


@router.post("/{tool_name}/execute")
def execute_tool(
    tool_name: str,
    body: dict[str, Any],
    request: Request,
    registry: ToolRegistry = Depends(get_tool_registry),
):

    try:
        tool = registry.get(tool_name)

    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Tool not found.",
        )

    try:
        # Validate the tool-specific input.
        validated_input = tool.input_model.model_validate(body)

    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(
                include_url=False,
                include_context=False,
                include_input=False,
            ),
        )

    try:
        repository_id = validated_input.repository_id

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

        result = registry.execute(
            tool_name,
            **validated_input.model_dump(),
        )

        return {
            "tool": tool_name,
            "repository_id": repository_id,
            "result": result,
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Tool execution failed: %s",
            tool_name,
        )

        raise HTTPException(
            status_code=500,
            detail="Tool execution failed.",
        )