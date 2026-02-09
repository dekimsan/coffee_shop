"""
Pydantic schemas for users.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


class UserResponse(BaseModel):
    """Full user information (API response)."""
    id: uuid.UUID = Field(..., description="User ID")
    email: EmailStr = Field(..., description="User email")
    first_name: str | None = Field(None, description="First name")
    last_name: str | None = Field(None, description="Last name")
    role: UserRole = Field(..., description="User role")
    is_verified: bool = Field(..., description="Email verification status")
    created_at: datetime = Field(..., description="Account creation time")
    updated_at: datetime = Field(..., description="Last update time")

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    """Partial user update (PATCH)."""
    first_name: str | None = Field(None, max_length=100, description="First name")
    last_name: str | None = Field(None, max_length=100, description="Last name")
    email: EmailStr | None = Field(None, description="New email address")


class UserAdminUpdate(UserUpdate):
    """Admin user update (extended fields)."""
    role: UserRole | None = Field(None, description="User role")
    is_verified: bool | None = Field(None, description="Verification status")


class UserListResponse(BaseModel):
    """Paginated user list response."""
    items: list[UserResponse] = Field(..., description="List of users")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    size: int = Field(..., description="Page size")
