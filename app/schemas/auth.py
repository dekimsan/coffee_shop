"""
Pydantic schemas for authentication.
"""

from pydantic import BaseModel, EmailStr, Field


class SignUpRequest(BaseModel):
    """Sign-up request body."""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=8, max_length=128, description="User password (min 8 chars)")
    first_name: str | None = Field(None, max_length=100, description="First name (optional)")
    last_name: str | None = Field(None, max_length=100, description="Last name (optional)")


class LoginRequest(BaseModel):
    """Login request body."""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class TokenResponse(BaseModel):
    """JWT token pair response."""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")


class RefreshRequest(BaseModel):
    """Access token refresh request."""
    refresh_token: str = Field(..., description="JWT refresh token")


class VerifyRequest(BaseModel):
    """Email verification request."""
    email: EmailStr = Field(..., description="User email address")
    code: str = Field(..., description="Verification code from email/console")


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str = Field(..., description="Response message")
