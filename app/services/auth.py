"""
Authentication service - registration, login, verification, token refresh.
"""

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import BadRequestError, ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.services.user import get_user_by_email, create_user, update_user


def _generate_verification_code() -> str:
    """Generate a random numeric verification code."""
    length = settings.VERIFICATION_CODE_LENGTH
    return "".join([str(secrets.randbelow(10)) for _ in range(length)])


async def signup(
    session: AsyncSession,
    email: str,
    password: str,
    first_name: str | None = None,
    last_name: str | None = None,
) -> User:
    """
    Register a new user.
    Checks email uniqueness, hashes the password,
    generates a verification code and prints it to the console.
    """
    # Check email uniqueness
    existing = await get_user_by_email(session, email)
    if existing:
        raise ConflictError(detail="User with this email already exists")

    # Generate verification code
    code = _generate_verification_code()
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.VERIFICATION_CODE_EXPIRE_MINUTES
    )

    # Create user
    user = await create_user(
        session,
        email=email,
        hashed_password=hash_password(password),
        first_name=first_name,
        last_name=last_name,
        verification_code=code,
        verification_expires_at=expires_at,
    )

    # Print verification code to console (instead of sending email/SMS)
    print(f"\n{'='*50}")
    print(f"  VERIFICATION CODE for {email}")
    print(f"  Code: {code}")
    print(f"  Expires at: {expires_at.isoformat()}")
    print(f"{'='*50}\n")

    return user


async def login(
    session: AsyncSession,
    email: str,
    password: str,
) -> dict:
    """
    Authenticate a user.
    Validates email and password, returns a JWT token pair.
    """
    user = await get_user_by_email(session, email)

    if not user or not verify_password(password, user.hashed_password):
        raise UnauthorizedError(detail="Invalid email or password")

    # Generate tokens
    access_token = create_access_token(
        subject=str(user.id),
        extra={"role": user.role.value},
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


async def refresh_tokens(
    session: AsyncSession,
    refresh_token: str,
) -> dict:
    """
    Refresh the access token using a valid refresh token.
    """
    payload = decode_token(refresh_token)

    if not payload or payload.get("type") != "refresh":
        raise UnauthorizedError(detail="Invalid or expired refresh token")

    user_id = payload.get("sub")
    from app.services.user import get_user_by_id
    import uuid

    user = await get_user_by_id(session, uuid.UUID(user_id))
    if not user:
        raise UnauthorizedError(detail="User not found")

    # New token pair
    new_access = create_access_token(
        subject=str(user.id),
        extra={"role": user.role.value},
    )
    new_refresh = create_refresh_token(subject=str(user.id))

    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
    }


async def verify_email(
    session: AsyncSession,
    email: str,
    code: str,
) -> User:
    """
    Verify a user's email address using the verification code.
    """
    user = await get_user_by_email(session, email)

    if not user:
        raise BadRequestError(detail="User not found")

    if user.is_verified:
        raise BadRequestError(detail="User is already verified")

    if not user.verification_code or user.verification_code != code:
        raise BadRequestError(detail="Invalid verification code")

    if user.verification_expires_at and user.verification_expires_at < datetime.now(timezone.utc):
        raise BadRequestError(detail="Verification code has expired")

    # Update verification status
    user = await update_user(
        session,
        user,
        is_verified=True,
        verification_code=None,
        verification_expires_at=None,
    )

    return user
