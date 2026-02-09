"""
User service - CRUD operations on the users table.
"""

import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def get_user_by_id(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    """Get a user by their ID."""
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    """Get a user by their email address."""
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def create_user(session: AsyncSession, **kwargs) -> User:
    """Create a new user."""
    user = User(**kwargs)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def update_user(session: AsyncSession, user: User, **kwargs) -> User:
    """Update user fields."""
    for key, value in kwargs.items():
        setattr(user, key, value)
    await session.commit()
    await session.refresh(user)
    return user


async def delete_user(session: AsyncSession, user: User) -> None:
    """Delete a user from the database."""
    await session.delete(user)
    await session.commit()


async def get_users_paginated(
    session: AsyncSession,
    page: int = 1,
    size: int = 20,
) -> tuple[list[User], int]:
    """
    Get a paginated list of users.
    Returns a tuple of (user list, total count).
    """
    # Total count
    count_query = select(func.count()).select_from(User)
    total_result = await session.execute(count_query)
    total = total_result.scalar()

    # Paginated query
    offset = (page - 1) * size
    query = select(User).order_by(User.created_at.desc()).offset(offset).limit(size)
    result = await session.execute(query)
    users = list(result.scalars().all())

    return users, total
