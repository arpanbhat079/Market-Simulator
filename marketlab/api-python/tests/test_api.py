import asyncio
import httpx
from marketlab_api.main import app
from marketlab_api.models import AgentMix, SimulationConfig


async def request(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def test_health():
    assert asyncio.run(request("GET", "/api/health")).json() == {"status": "ok"}


def test_config_validation():
    config = SimulationConfig(agent_count=5, tick_count=10, mix=AgentMix())
    assert config.seed == 42
    response = asyncio.run(request("POST", "/api/simulations", json={"agent_count": 0}))
    assert response.status_code == 422


def test_missing_simulation():
    assert asyncio.run(request("GET", "/api/simulations/not-real")).status_code == 404
