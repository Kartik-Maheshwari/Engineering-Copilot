
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.config.settings import get_settings
from app.services.chat_service import ChatService
from app.services.rate_limit_service import (
    RateLimitExceeded,
    RateLimitService,
    RateLimitStorageError,
)


router = APIRouter(prefix="/api")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class ChatResponse(BaseModel):
    answer: str


@router.post("/chat", response_model=ChatResponse)
def chat(
    chat_request: ChatRequest,
    request: Request,
) -> ChatResponse:
    try:
        settings = get_settings()

        # Enforce the anonymous daily limit before calling Gemini.
        if settings.rate_limit_enabled:
            client_ip = (
                request.client.host
                if request.client
                else None
            )

            if not client_ip:
                raise RateLimitStorageError(
                    "Client IP could not be identified."
                )

            rate_limiter = RateLimitService()
            rate_limiter.consume_request(client_ip)

        service = ChatService()
        answer = service.chat(chat_request.message)

        return ChatResponse(answer=answer)

    except RateLimitExceeded:
        raise HTTPException(
            status_code=429,
            detail="Daily request limit exceeded. Please try again tomorrow.",
        )

    except RateLimitStorageError:
        raise HTTPException(
            status_code=503,
            detail="Request limit service is temporarily unavailable.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate response.",
        )
