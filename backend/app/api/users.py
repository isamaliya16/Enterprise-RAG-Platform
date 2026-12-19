from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models import User, Role, Department
from app.api.dependencies import require_permission
from app.schemas.users import UserListItem, UserUpdateRequest
from fastapi.responses import Response
from app.services.security import hash_password
from app.services.audit import record_audit


from app.schemas.users import (
    UserListItem,
    UserUpdateRequest,
    PasswordResetRequest,
)

router = APIRouter(
    prefix="/api/v1/users",
    tags=["User Management"],
)


def require_admin_user(current_user: User):
    if current_user.role is None or current_user.role.name.lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can manage users.",
        )


@router.get("/", response_model=list[UserListItem])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("user:manage")
    ),
):
    require_admin_user(current_user)

    users = db.scalars(
        select(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
        )
        .order_by(User.id)
    ).unique().all()

    return [
        {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role.name if user.role else "unknown",
            "department_id": user.department_id,
            "department_name": (
                user.department.name if user.department else None
            ),
            "is_active": user.is_active,
            "created_at": user.created_at,
        }
        for user in users
    ]


@router.get("/options")
def get_user_management_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("user:manage")
    ),
):
    require_admin_user(current_user)

    roles = db.scalars(
        select(Role).order_by(Role.id)
    ).all()

    departments = db.scalars(
        select(Department).order_by(Department.id)
    ).all()

    return {
        "roles": [
            {
                "id": role.id,
                "name": role.name,
            }
            for role in roles
        ],
        "departments": [
            {
                "id": department.id,
                "name": department.name,
            }
            for department in departments
        ],
    }

@router.get("/{user_id}", response_model=UserListItem)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("user:manage")
    ),
):
    require_admin_user(current_user)

    user = db.scalar(
        select(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
        )
        .where(User.id == user_id)
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.name if user.role else "unknown",
        "department_id": user.department_id,
        "department_name": (
            user.department.name if user.department else None
        ),
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


@router.patch("/{user_id}", response_model=UserListItem)
def update_user(
    user_id: int,
    user_data: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("user:manage")
    ),
):
    require_admin_user(current_user)

    updates = user_data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No update fields provided.",
        )

    user = db.scalar(
        select(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
        )
        .where(User.id == user_id)
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    # Prevent administrators from locking themselves out.
    # Only a real change is blocked: re-sending the current role or
    # keeping the account active is harmless and must be accepted.
    if user.id == current_user.id:
        role_changed = (
            "role_id" in updates
            and updates["role_id"] is not None
            and updates["role_id"] != user.role_id
        )

        if role_changed or updates.get("is_active") is False:
            raise HTTPException(
                status_code=400,
                detail="You cannot change your own role or deactivate your account.",
            )

    if "role_id" in updates:
        if updates["role_id"] is None:
            raise HTTPException(
                status_code=400,
                detail="Role cannot be empty.",
            )

        role = db.get(Role, updates["role_id"])

        if role is None:
            raise HTTPException(
                status_code=404,
                detail="Role not found.",
            )

        # Do not remove the last active administrator.
        if (
            user.is_active
            and user.role is not None
            and user.role.name.lower() == "admin"
            and role.name.lower() != "admin"
        ):
            active_admins = db.scalar(
                select(func.count(User.id))
                .join(User.role)
                .where(
                    User.is_active.is_(True),
                    func.lower(Role.name) == "admin",
                )
            ) or 0

            if active_admins <= 1:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot remove the last active administrator.",
                )

        user.role = role

    if "department_id" in updates:
        department_id = updates["department_id"]

        if department_id is not None:
            department = db.get(Department, department_id)

            if department is None:
                raise HTTPException(
                    status_code=404,
                    detail="Department not found.",
                )

        user.department_id = department_id

    if "is_active" in updates:
        if updates["is_active"] is None:
            raise HTTPException(
                status_code=400,
                detail="Account status cannot be empty.",
            )
        new_status = updates["is_active"]

        if (
            user.is_active
            and not new_status
            and user.role is not None
            and user.role.name.lower() == "admin"
        ):
            active_admins = db.scalar(
                select(func.count(User.id))
                .join(User.role)
                .where(
                    User.is_active.is_(True),
                    func.lower(Role.name) == "admin",
                )
            ) or 0

            if active_admins <= 1:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot deactivate the last active administrator.",
                )

        user.is_active = new_status

    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update user.",
        )

    record_audit(
        db,
        current_user,
        "user.update",
        "user",
        user.id,
        f"fields={sorted(updates)} | role={user.role.name if user.role else None}"
        f" | department={user.department.name if user.department else None}"
        f" | active={user.is_active}",
    )

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.name if user.role else "unknown",
        "department_id": user.department_id,
        "department_name": (
            user.department.name if user.department else None
        ),
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


@router.post(
    "/{user_id}/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
)
def reset_user_password(
    user_id: int,
    password_data: PasswordResetRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("user:manage")
    ),
):
    require_admin_user(current_user)

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    try:
        user.hashed_password = hash_password(
            password_data.new_password
        )
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to reset password.",
        )

    # The password itself is never logged.
    record_audit(
        db,
        current_user,
        "user.password_reset",
        "user",
        user.id,
        user.email,
    )

    return Response(status_code=204)