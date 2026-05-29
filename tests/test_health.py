import pytest


@pytest.mark.parametrize("path", ["/health", "/healthz"])
async def test_health_endpoints(client, path):
    r = await client.get(path)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "model" in body
