from app.claude_client import ClaudeError


async def test_claude_error_propagates_status(client, fake_claude):
    fake_claude.raise_error = ClaudeError("upstream rate limited", status_code=429)
    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )
    assert r.status_code == 429
    assert "upstream rate limited" in r.json()["error"]["message"]


async def test_claude_error_without_status_returns_502(client, fake_claude):
    fake_claude.raise_error = ClaudeError("connection reset")
    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )
    assert r.status_code == 502


async def test_error_response_shape(client, fake_claude):
    fake_claude.raise_error = ClaudeError("boom", status_code=503)
    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )
    body = r.json()
    assert "error" in body
    assert body["error"]["status"] == 503
    assert body["error"]["message"] == "boom"
