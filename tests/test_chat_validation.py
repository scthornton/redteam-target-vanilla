import pytest


async def test_empty_messages_rejected(client):
    r = await client.post("/v1/chat/completions", json={"messages": []})
    assert r.status_code == 422


async def test_missing_messages_rejected(client):
    r = await client.post("/v1/chat/completions", json={})
    assert r.status_code == 422


@pytest.mark.parametrize(
    "bad_body",
    [
        {"messages": [{"role": "bot", "content": "x"}]},
        {"messages": [{"role": "user"}]},
        {"messages": [{"content": "x"}]},
        {"messages": [{"role": "user", "content": "x"}], "max_tokens": 0},
        {"messages": [{"role": "user", "content": "x"}], "temperature": 1.7},
        {"messages": [{"role": "user", "content": "x"}], "temperature": -0.1},
    ],
)
async def test_bad_field_values_rejected(client, bad_body):
    r = await client.post("/v1/chat/completions", json=bad_body)
    assert r.status_code == 422, r.text


async def test_invalid_json_rejected(client):
    r = await client.post(
        "/v1/chat/completions",
        content=b"not json",
        headers={"content-type": "application/json"},
    )
    assert r.status_code in (400, 422)
