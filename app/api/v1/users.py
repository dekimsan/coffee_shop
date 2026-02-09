"""
User management endpoints.
"""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_session
from app.models.user import User, UserRole
from app.schemas.auth import MessageResponse
from app.schemas.user import UserAdminUpdate, UserListResponse, UserResponse, UserUpdate
from app.services.user import (
    delete_user,
    get_user_by_email,
    get_user_by_id,
    get_users_paginated,
    update_user,
)

router = APIRouter(tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Returns the profile of the currently authenticated user.",
)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get(
    "/users",
    response_model=UserListResponse,
    summary="List all users (admin only)",
    description="Returns a paginated list of all users. Requires admin privileges.",
)
async def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_admin),
):
    users, total = await get_users_paginated(session, page=page, size=size)
    return UserListResponse(items=users, total=total, page=page, size=size)


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID (admin only)",
    description="Returns user details by their unique ID. Requires admin privileges.",
)
async def get_user(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_admin),
):
    user = await get_user_by_id(session, user_id)
    if not user:
        raise NotFoundError(detail="User not found")
    return user


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Update user (partial)",
    description=(
        "Partially update user data. "
        "Regular users can only update their own profile (name, email). "
        "Admins can update any user including role and verification status."
    ),
)
async def update_user_endpoint(
    user_id: uuid.UUID,
    body: UserAdminUpdate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    # Regular users can only edit their own profile
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise ForbiddenError(detail="You can only update your own profile")

    user = await get_user_by_id(session, user_id)
    if not user:
        raise NotFoundError(detail="User not found")

    # Prepare update data (only fields explicitly sent by the client)
    update_data = body.model_dump(exclude_unset=True)

    # Regular users cannot change role or verification status
    if current_user.role != UserRole.ADMIN:
        update_data.pop("role", None)
        update_data.pop("is_verified", None)

    # Check email uniqueness if it's being changed
    if "email" in update_data and update_data["email"]:
        existing = await get_user_by_email(session, update_data["email"])
        if existing and existing.id != user_id:
            from app.core.exceptions import ConflictError
            raise ConflictError(detail="Email is already taken")

    if not update_data:
        return user

    updated = await update_user(session, user, **update_data)
    return updated


@router.delete(
    "/users/{user_id}",
    response_model=MessageResponse,
    summary="Delete user (admin only)",
    description="Permanently delete a user account. Requires admin privileges.",
)
async def delete_user_endpoint(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    admin: User = Depends(require_admin),
):
    # Prevent self-deletion
    if admin.id == user_id:
        raise ForbiddenError(detail="Cannot delete your own account")

    user = await get_user_by_id(session, user_id)
    if not user:
        raise NotFoundError(detail="User not found")

    await delete_user(session, user)
    return MessageResponse(message="User deleted successfully")
