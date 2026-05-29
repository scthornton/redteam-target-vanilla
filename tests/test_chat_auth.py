"""
Tests for the optional API_KEY gate. When API_KEY is set, requests must include
Authorization: Bearer <key>.
"""
from app import main as main_module
from app.config import settings


async def test_no_auth_required_when_api_key_unset(client):
    main_module.settings = settings
    settings.api_key = None
    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )
    assert r.status_code == 200


async def test_auth_enforced_when_api_key_set(client, monkeypatch):
    monkeypatch.setattr(main_module.settings, "api_key", "secret-token")
    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )
    assert r.status_code == 401

    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
        headers={"Authorization": "Bearer wrong"},
    )
    assert r.status_code == 401

    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
        headers={"Authorization": "Bearer secret-token"},
    )
    assert r.status_code == 200
