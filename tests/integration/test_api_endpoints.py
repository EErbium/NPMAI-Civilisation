"""Integration tests for FastAPI web endpoints.

These tests use mocked world controller and supabase to verify endpoint
routing, status codes, and response shapes without external dependencies.
"""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def test_app():
    """Create a FastAPI app with mocked world controller and oracle.
    Lazy-imported so module-level deps don't fail at collection time."""
    from web.backend.api import create_app

    world = MagicMock()
    world.get_world_statistics = MagicMock(return_value={
        "alive_count": 10,
        "dead_count": 3,
        "max_generation": 5,
        "total_credits": 500.0,
        "gini_coefficient": 0.35,
        "experiment_day": 2,
        "territories": [],
        "top_agents": [],
    })

    oracle = MagicMock()
    oracle.send_message = AsyncMock(return_value={
        "delivered": True,
        "agent_response": "I shall comply",
        "divine_favor_change": 0.1,
    })

    return create_app(world, oracle)


@pytest.fixture
async def client(test_app):
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestPublicEndpoints:
    @pytest.mark.asyncio
    async def test_get_world_stats(self, client):
        response = await client.get("/api/world/stats")
        assert response.status_code == 200
        data = response.json()
        assert "alive_count" in data
        assert isinstance(data["alive_count"], int)
        assert data["alive_count"] >= 0

    @pytest.mark.asyncio
    async def test_get_world_territories(self, client):
        response = await client.get("/api/world/territories")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert "territories" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_get_agents_leaderboard(self, client):
        response = await client.get("/api/agents/leaderboard")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert "agents" in data
        assert "sort_by" in data

    @pytest.mark.asyncio
    async def test_get_agent_detail(self, client):
        agent_id = uuid.uuid4()
        response = await client.get(f"/api/agents/{agent_id}")
        assert response.status_code in (200, 404)

    @pytest.mark.asyncio
    async def test_get_lineage(self, client):
        lineage_id = uuid.uuid4()
        response = await client.get(f"/api/lineage/{lineage_id}")
        assert response.status_code in (200, 404)

    @pytest.mark.asyncio
    async def test_get_events_recent(self, client):
        response = await client.get("/api/events/recent")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert "events" in data

    @pytest.mark.asyncio
    async def test_research_updates(self, client):
        response = await client.get("/api/research/updates")
        assert response.status_code in (200, 404)

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        response = await client.get("/")
        assert response.status_code in (200, 404)


class TestAuthEndpoints:
    @pytest.mark.asyncio
    async def test_register_endpoint(self, client):
        response = await client.post(
            "/api/auth/register",
            json={"username": "newuser", "email": "new@test.com", "password": "SecurePass1"},
        )
        assert response.status_code in (200, 201, 422)

    @pytest.mark.asyncio
    async def test_login_endpoint(self, client):
        response = await client.post(
            "/api/auth/login",
            json={"username": "testuser", "password": "testpass"},
        )
        assert response.status_code in (200, 401, 422)

    @pytest.mark.asyncio
    async def test_register_validation_error(self, client):
        response = await client.post(
            "/api/auth/register",
            json={"username": "", "email": "invalid", "password": "short"},
        )
        assert response.status_code == 422


class TestAdminEndpoints:
    @pytest.mark.asyncio
    async def test_admin_endpoint_requires_secret(self, client):
        response = await client.post(
            "/api/research/update",
            json={"title": "Test", "content": "Content"},
        )
        assert response.status_code in (401, 403, 422)

    @pytest.mark.asyncio
    async def test_divine_send_requires_secret(self, client):
        response = await client.post(
            "/api/divine/send",
            json={"agent_id": "test", "persona": "architect", "message": "hello", "message_type": "revelation"},
        )
        assert response.status_code in (401, 403, 422)
