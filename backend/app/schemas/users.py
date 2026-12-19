from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    department_id: int | None = None
    department_name: str | None = None
    is_active: bool
    created_at: datetime


class UserUpdateRequest(BaseModel):
    role_id: int | None = Field(default=None, gt=0)
    department_id: int | None = Field(default=None, gt=0)
    is_active: bool | None = None


class PasswordResetRequest(BaseModel):
    new_password: str = Field(
        min_length=12,
        max_length=128
    )