
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.models import User
from app.api.dependencies import require_permission
from app.agents.routing_graph import run_routing_graph


router = APIRouter(
    prefix="/api/v1/chat",
    tags=["RAG Chat"],
)


class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    thread_id: str = Field(
        default="main",
        min_length=1,
        max_length=100,
    )


@router.post("/ask")
def ask_question(
    request: ChatRequest,
    current_user: User = Depends(
        require_permission("chat:use")
    ),
):
    is_admin = (
        current_user.role is not None
        and current_user.role.name.lower() == "admin"
    )

    if not is_admin and current_user.department_id is None:
        raise HTTPException(
            status_code=403,
            detail="You must be assigned to a department to use document search.",
        )

    try:
        result = run_routing_graph(
            question=request.question,
            user_id=current_user.id,
            department_id=current_user.department_id,
            is_admin=is_admin,
            thread_id=request.thread_id,
            limit=request.limit,
        )

        return result

    except PermissionError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred.",
        ) from exc
