"""
Endpoint dependencies (Depends).
Extracts the current user from JWT, checks roles.
"""

import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.database import get_session
from app.models.user import User, UserRole
from app.services.user import get_user_by_id

# Bearer authorization scheme
security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    """
    Extract the current user from an access JWT token.
    Used as a dependency in protected endpoints.
    """
    if not credentials:
        raise UnauthorizedError(detail="Authentication required")

    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise UnauthorizedError(detail="Invalid or expired access token")

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise UnauthorizedError(detail="Invalid token payload")

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise UnauthorizedError(detail="Invalid token payload")

    user = await get_user_by_id(session, user_id)
    if not user:
        raise UnauthorizedError(detail="User not found")

    return user


async def require_verified(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the user has completed email verification."""
    if not current_user.is_verified:
        raise ForbiddenError(detail="Email verification required")
    return current_user


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the user has admin role."""
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError(detail="Admin access required")
    return current_user
