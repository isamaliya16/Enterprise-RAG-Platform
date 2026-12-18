
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.auth import (
    RegisterRequest,
    UserResponse,
    LoginRequest,
    TokenResponse,
    CurrentUserResponse,
)
from app.services.auth_service import register_user, login_user
from app.api.dependencies import get_current_user

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data: RegisterRequest,
    db: Session = Depends(get_db),
):
    return register_user(db, user_data)


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    user_data: LoginRequest,
    db: Session = Depends(get_db),
):
    return login_user(
        db,
        user_data.email,
        user_data.password,
    )


@router.get(
    "/me",
    response_model=CurrentUserResponse,
)
def get_my_profile(
    current_user=Depends(get_current_user),
):
    role = current_user.role

    permissions = (
        sorted(permission.name for permission in role.permissions)
        if role is not None
        else []
    )

    department = current_user.department

    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "role": role.name if role else None,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at,
        "permissions": permissions,
        "department_id": current_user.department_id,
        "department_name": department.name if department else None,
    }
