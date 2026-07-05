"""Tests for platform content and developer profile endpoints."""

import pytest
from httpx import AsyncClient

from trading_platform.main import create_app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_developer_profile_endpoint_returns_defaults() -> None:
    """Developer profile endpoint should expose the configured profile."""
    async with AsyncClient(app=create_app(), base_url="http://test") as client:
        response = await client.get("/api/v1/platform/developer")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Tamzid Hossain Patowary"
    assert data["role"] == "Principal Software Architect & Quantitative Trading Engineer"


@pytest.mark.asyncio
async def test_developer_profile_endpoint_updates_content() -> None:
    """Update requests should persist developer profile changes."""
    async with AsyncClient(app=create_app(), base_url="http://test") as client:
        update_payload = {
            "name": "Test Developer",
            "role": "AI Engineer",
            "summary": "Updated summary",
            "skills": ["Python", "React"],
            "email": "developer@example.com",
            "portfolio": [{"title": "Demo", "description": "Example project"}],
        }
        response = await client.put("/api/v1/platform/developer", json=update_payload)
        follow_up = await client.get("/api/v1/platform/developer")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Developer"
    assert data["skills"] == ["Python", "React"]
    assert follow_up.json()["email"] == "developer@example.com"

