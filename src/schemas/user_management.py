"""Schemas for enterprise user management."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


UserRole = Literal["employee", "hr_manager", "admin"]


class UserUpdateRequest(BaseModel):
    """Fields that a tenant administrator can update."""

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    role: UserRole | None = None

    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if all(
            value is None
            for value in (
                self.full_name,
                self.role,
                self.is_active,
            )
        ):
            raise ValueError("At least one update field is required.")

        return self


class UserListResponse(BaseModel):
    items: list["ManagedUserResponse"]
    total: int
    limit: int
    offset: int


class ManagedUserResponse(BaseModel):
    id: str
    tenant_id: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class UserStatusResponse(BaseModel):
    user_id: str
    is_active: bool
    message: str


class UserDeleteResponse(BaseModel):
    user_id: str
    message: str