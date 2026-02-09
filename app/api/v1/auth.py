"""
Authentication endpoints: registration, login, token refresh, verification.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    SignUpRequest,
    TokenResponse,
    VerifyRequest,
)
from app.schemas.user import UserResponse
from app.services.auth import login, refresh_tokens, signup, verify_email

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description=(
        "Create a new user account with email and password. "
        "After registration, the user receives 'unverified' status. "
        "A verification code is printed to the server console."
    ),
)
async def signup_endpoint(
    body: SignUpRequest,
    session: AsyncSession = Depends(get_session),
):
    user = await signup(
        session,
        email=body.email,
        password=body.password,
        first_name=body.first_name,
        last_name=body.last_name,
    )
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user",
    description=(
        "Authenticate with email and password. "
        "Returns a pair of JWT tokens: access (short-lived) and refresh (long-lived)."
    ),
)
async def login_endpoint(
    body: LoginRequest,
    session: AsyncSession = Depends(get_session),
):
    tokens = await login(session, email=body.email, password=body.password)
    return tokens


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description=(
        "Exchange a valid refresh token for a new pair of access and refresh tokens. "
        "The old refresh token is invalidated."
    ),
)
async def refresh_endpoint(
    body: RefreshRequest,
    session: AsyncSession = Depends(get_session),
):
    tokens = await refresh_tokens(session, refresh_token=body.refresh_token)
    return tokens


@router.post(
    "/verify",
    response_model=MessageResponse,
    summary="Verify user email",
    description=(
        "Verify user email using the code received after registration. "
        "After successful verification, the user status changes to 'verified'."
    ),
)
async def verify_endpoint(
    body: VerifyRequest,
    session: AsyncSession = Depends(get_session),
):
    await verify_email(session, email=body.email, code=body.code)
    return MessageResponse(message="Email verified successfully")
