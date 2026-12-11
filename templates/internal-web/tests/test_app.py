from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from backend.main import create_app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_serves_frontend_and_preserves_api_route(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<h1>Starter page</h1>", encoding="utf-8")
    transport = ASGITransport(app=create_app(tmp_path))
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        page = await client.get("/")
        assert page.status_code == 200
        assert "<h1>Starter page</h1>" in page.text

        health = await client.get("/api/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}


@pytest.mark.anyio
async def test_api_can_start_before_frontend_is_built(tmp_path: Path) -> None:
    transport = ASGITransport(app=create_app(tmp_path / "missing"))
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        assert (await client.get("/api/health")).status_code == 200
        assert (await client.get("/")).status_code == 404
