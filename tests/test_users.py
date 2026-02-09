"""
Tests for user management endpoints: /me, /users, /users/{id}.
"""

import uuid

import pytest
from httpx import AsyncClient

from app.models.user import User
from tests.conftest import auth_headers


@pytest.mark.asyncio
class TestGetMe:
    """GET /api/v1/me"""

    async def test_get_me_success(self, client: AsyncClient, test_user: User):
        """Authenticated user can get their profile."""
        response = await client.get("/api/v1/me", headers=auth_headers(test_user))
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["first_name"] == test_user.first_name

    async def test_get_me_unauthenticated(self, client: AsyncClient):
        """Unauthenticated request returns 401."""
        response = await client.get("/api/v1/me")
        assert response.status_code == 401

    async def test_get_me_invalid_token(self, client: AsyncClient):
        """Invalid token returns 401."""
        response = await client.get(
            "/api/v1/me", headers={"Authorization": "Bearer invalid.token"}
        )
        assert response.status_code == 401


@pytest.mark.asyncio
class TestListUsers:
    """GET /api/v1/users"""

    async def test_list_users_admin(self, client: AsyncClient, admin_user: User):
        """Admin can list all users."""
        response = await client.get("/api/v1/users", headers=auth_headers(admin_user))
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "size" in data

    async def test_list_users_non_admin(self, client: AsyncClient, test_user: User):
        """Regular user gets 403."""
        response = await client.get("/api/v1/users", headers=auth_headers(test_user))
        assert response.status_code == 403

    async def test_list_users_unauthenticated(self, client: AsyncClient):
        """Unauthenticated request returns 401."""
        response = await client.get("/api/v1/users")
        assert response.status_code == 401

    async def test_list_users_pagination(self, client: AsyncClient, admin_user: User):
        """Admin can paginate users list."""
        response = await client.get(
            "/api/v1/users?page=1&size=5", headers=auth_headers(admin_user)
        )
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["size"] == 5


@pytest.mark.asyncio
class TestGetUser:
    """GET /api/v1/users/{id}"""

    async def test_get_user_admin(
        self, client: AsyncClient, admin_user: User, test_user: User
    ):
        """Admin can get any user by ID."""
        response = await client.get(
            f"/api/v1/users/{test_user.id}", headers=auth_headers(admin_user)
        )
        assert response.status_code == 200
        assert response.json()["email"] == test_user.email

    async def test_get_user_not_found(self, client: AsyncClient, admin_user: User):
        """Non-existent user ID returns 404."""
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/v1/users/{fake_id}", headers=auth_headers(admin_user)
        )
        assert response.status_code == 404

    async def test_get_user_non_admin(self, client: AsyncClient, test_user: User):
        """Regular user cannot get other users."""
        response = await client.get(
            f"/api/v1/users/{test_user.id}", headers=auth_headers(test_user)
        )
        assert response.status_code == 403


@pytest.mark.asyncio
class TestUpdateUser:
    """PATCH /api/v1/users/{id}"""

    async def test_update_own_profile(self, client: AsyncClient, test_user: User):
        """User can update their own name."""
        response = await client.patch(
            f"/api/v1/users/{test_user.id}",
            headers=auth_headers(test_user),
            json={"first_name": "Updated"},
        )
        assert response.status_code == 200
        assert response.json()["first_name"] == "Updated"

    async def test_update_other_user_forbidden(
        self, client: AsyncClient, test_user: User, verified_user: User
    ):
        """Regular user cannot update another user's profile."""
        response = await client.patch(
            f"/api/v1/users/{verified_user.id}",
            headers=auth_headers(test_user),
            json={"first_name": "Hacked"},
        )
        assert response.status_code == 403

    async def test_admin_update_any_user(
        self, client: AsyncClient, admin_user: User, test_user: User
    ):
        """Admin can update any user including role."""
        response = await client.patch(
            f"/api/v1/users/{test_user.id}",
            headers=auth_headers(admin_user),
            json={"role": "admin", "is_verified": True},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "admin"
        assert data["is_verified"] is True

    async def test_user_cannot_change_own_role(
        self, client: AsyncClient, test_user: User
    ):
        """Regular user cannot change their own role."""
        response = await client.patch(
            f"/api/v1/users/{test_user.id}",
            headers=auth_headers(test_user),
            json={"role": "admin"},
        )
        assert response.status_code == 200
        # Role should remain unchanged
        assert response.json()["role"] == "user"

    async def test_update_not_found(self, client: AsyncClient, admin_user: User):
        """Updating non-existent user returns 404."""
        fake_id = uuid.uuid4()
        response = await client.patch(
            f"/api/v1/users/{fake_id}",
            headers=auth_headers(admin_user),
            json={"first_name": "Ghost"},
        )
        assert response.status_code == 404


@pytest.mark.asyncio
class TestDeleteUser:
    """DELETE /api/v1/users/{id}"""

    async def test_admin_delete_user(
        self, client: AsyncClient, admin_user: User, test_user: User
    ):
        """Admin can delete another user."""
        response = await client.delete(
            f"/api/v1/users/{test_user.id}", headers=auth_headers(admin_user)
        )
        assert response.status_code == 200
        assert "deleted" in response.json()["message"].lower()

    async def test_admin_cannot_delete_self(
        self, client: AsyncClient, admin_user: User
    ):
        """Admin cannot delete their own account."""
        response = await client.delete(
            f"/api/v1/users/{admin_user.id}", headers=auth_headers(admin_user)
        )
        assert response.status_code == 403

    async def test_non_admin_cannot_delete(
        self, client: AsyncClient, test_user: User, verified_user: User
    ):
        """Regular user cannot delete anyone."""
        response = await client.delete(
            f"/api/v1/users/{verified_user.id}", headers=auth_headers(test_user)
        )
        assert response.status_code == 403

    async def test_delete_not_found(self, client: AsyncClient, admin_user: User):
        """Deleting non-existent user returns 404."""
        fake_id = uuid.uuid4()
        response = await client.delete(
            f"/api/v1/users/{fake_id}", headers=auth_headers(admin_user)
        )
        assert response.status_code == 404
