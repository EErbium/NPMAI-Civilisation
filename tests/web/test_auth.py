import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import jwt as pyjwt
import pytest
from fastapi import Request

from web.backend.auth import (
    User, _bearer_scheme,
    get_current_user, get_client_ip,
    register, login, ensure_users_table,
    require_admin, get_optional_user,
    JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRY_SECONDS,
)


class TestUserDataclass:
    def test_create_user(self):
        user = User(
            user_id="u1", username="testuser", email="test@example.com",
            registered_at="2026-01-01", agent_slots=3,
            subscription_tier="free", is_admin=False,
        )
        assert user.username == "testuser"
        assert user.is_admin is False

    def test_admin_user(self):
        user = User(
            user_id="u1", username="admin", email="admin@example.com",
            registered_at="2026-01-01", agent_slots=10,
            subscription_tier="admin", is_admin=True,
        )
        assert user.is_admin is True


@pytest.mark.asyncio
class TestAuthFunctions:
    async def test_register_success(self, mock_supabase):
        token = await register(
            username="newuser",
            email="new@test.com",
            password="SecurePass1",
            ip_address="127.0.0.1",
        )
        assert isinstance(token, str)
        assert len(token) > 20

        users = mock_supabase._tables.get("users", [])
        assert len(users) == 1
        assert users[0]["username"] == "newuser"

    async def test_register_weak_password(self, mock_supabase):
        with pytest.raises(Exception):
            await register("weak", "weak@test.com", "short", "127.0.0.1")

    async def test_register_invalid_username(self, mock_supabase):
        with pytest.raises(Exception):
            await register("ab", "ab@test.com", "SecurePass1", "127.0.0.1")

    async def test_register_invalid_email(self, mock_supabase):
        with pytest.raises(Exception):
            await register("validuser", "notanemail", "SecurePass1", "127.0.0.1")

    async def test_login_success(self, mock_supabase):
        await register(
            username="loginuser",
            email="login@test.com",
            password="SecurePass1",
            ip_address="127.0.0.1",
        )
        token = await login(
            email="login@test.com",
            password="SecurePass1",
            ip_address="127.0.0.1",
        )
        assert isinstance(token, str)
        assert len(token) > 20

    async def test_login_wrong_password(self, mock_supabase):
        await register("user1", "u1@test.com", "SecurePass1", "127.0.0.1")
        with pytest.raises(Exception):
            await login("u1@test.com", "WrongPassword", "127.0.0.1")

    async def test_login_nonexistent_user(self, mock_supabase):
        with pytest.raises(Exception):
            await login("nobody@test.com", "pass", "127.0.0.1")

    async def test_ensure_users_table(self, mock_supabase):
        await ensure_users_table()
        # Should not raise, Supabase is mocked

    async def test_get_client_ip(self):
        request = MagicMock(spec=Request)
        request.headers.get.return_value = None
        request.client.host = "192.168.1.1"
        assert get_client_ip(request) == "192.168.1.1"

    async def test_get_client_ip_via_xff(self):
        request = MagicMock(spec=Request)
        request.client.host = "127.0.0.1"
        request.headers.get.return_value = "10.0.0.1"
        assert get_client_ip(request) == "10.0.0.1"


class TestJWT:
    def test_jwt_token_creation_and_verification(self):
        user_id = str(uuid.uuid4())
        token = pyjwt.encode(
            {"sub": user_id, "email": "test@test.com", "is_admin": False, "exp": 9999999999},
            JWT_SECRET, algorithm=JWT_ALGORITHM,
        )
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        assert payload["sub"] == user_id
        assert payload["email"] == "test@test.com"

    def test_jwt_token_with_admin(self):
        token = pyjwt.encode(
            {"sub": "admin-id", "email": "admin@test.com", "is_admin": True, "exp": 9999999999},
            JWT_SECRET, algorithm=JWT_ALGORITHM,
        )
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        assert payload["is_admin"] is True

    def test_jwt_invalid_token_raises(self):
        with pytest.raises(Exception):
            pyjwt.decode("invalid.token.here", JWT_SECRET, algorithms=[JWT_ALGORITHM])
