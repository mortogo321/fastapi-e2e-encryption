import pytest
from httpx import AsyncClient, ASGITransport

from src.main import app
from src.middleware.api_key import _api_keys, reload_api_keys

TEST_API_KEY = "test-key-12345"


@pytest.fixture(autouse=True)
def setup_test_api_keys():
    """Set up test API keys before each test."""
    import src.middleware.api_key as api_key_module

    api_key_module._api_keys = {TEST_API_KEY}
    yield
    api_key_module._api_keys = None


@pytest.fixture
def client():
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    async with client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "secure-bridge-api"


@pytest.mark.asyncio
async def test_get_public_key(client: AsyncClient):
    async with client:
        response = await client.get(
            "/secure/public-key", headers={"X-API-Key": TEST_API_KEY}
        )
        assert response.status_code == 200
        data = response.json()
        assert "public_key" in data
        assert "-----BEGIN PUBLIC KEY-----" in data["public_key"]
        assert "key_version" in data
