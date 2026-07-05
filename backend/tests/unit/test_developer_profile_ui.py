"""Tests for richer developer profile editing flows."""

import pytest
from httpx import AsyncClient

from trading_platform.main import create_app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.asyncio
async def test_developer_profile_endpoint_accepts_portfolio_fields() -> None:
    """The profile endpoint should persist portfolio and social content."""
    async with AsyncClient(app=create_app(), base_url="http://test") as client:
        response = await client.put(
            "/api/v1/platform/developer",
            json={
                "name": "Ada Lovelace",
                "role": "Research Engineer",
                "summary": "Building intelligent systems",
                "skills": ["Python", "React"],
                "research_interests": ["AI", "Quant"],
                "social_links": {"x": "https://x.com/example"},
                "email": "ada@example.com",
                "website": "https://example.com",
                "github": "https://github.com/example",
                "linkedin": "https://linkedin.com/in/example",
                "portfolio": [{"title": "Quant Engine", "description": "Research platform"}],
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Ada Lovelace"
    assert data["portfolio"][0]["title"] == "Quant Engine"
    assert data["social_links"]["x"] == "https://x.com/example"

