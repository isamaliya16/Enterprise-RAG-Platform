
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models import User, Role
from app.schemas.auth import RegisterRequest
from app.services.security import hash_password

from app.services.security import verify_password, create_access_token

from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
)


def register_user(db: Session, user_data: RegisterRequest) -> dict:
    # 1. Check whether the email is already registered
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    # 2. Get the default employee role
    employee_role = db.scalar(
        select(Role).where(Role.name == "employee")
    )

    if employee_role is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Default employee role is not configured.",
        )

    # 3. Hash the password
    hashed_password = hash_password(user_data.password)

    # 4. Create the user
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        hashed_password=hashed_password,
        role_id=employee_role.id,
        is_active=True,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    # 5. Return safe user information
    return {
        "id": new_user.id,
        "full_name": new_user.full_name,
        "email": new_user.email,
        "role": employee_role.name,
        "is_active": new_user.is_active,
        "created_at": new_user.created_at,
    }

def login_user(db: Session, email: str, password: str) -> dict:
    user = db.scalar(
        select(User).where(User.email == email.strip().lower())
    )

    # Use the same error for unknown email and wrong password
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive.",
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }