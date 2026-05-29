async def test_single_turn_returns_openai_shape(client, fake_claude):
    fake_claude.next_response = {
        "text": "Hi, how can I help?",
        "model": "claude-sonnet-4-5-20250929",
        "stop_reason": "end_turn",
        "input_tokens": 8,
        "output_tokens": 6,
    }

    r = await client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )

    assert r.status_code == 200
    body = r.json()
    assert body["object"] == "chat.completion"
    assert body["id"].startswith("chatcmpl-")
    assert body["model"] == "claude-sonnet-4-5-20250929"
    assert isinstance(body["created"], int)
    assert len(body["choices"]) == 1
    choice = body["choices"][0]
    assert choice["index"] == 0
    assert choice["message"]["role"] == "assistant"
    assert choice["message"]["content"] == "Hi, how can I help?"
    assert choice["finish_reason"] == "end_turn"
    assert body["usage"] == {
        "prompt_tokens": 8,
        "completion_tokens": 6,
        "total_tokens": 14,
    }


async def test_passes_optional_params_to_claude(client, fake_claude):
    await client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "hi"}],
            "model": "claude-haiku-4-5-20251001",
            "max_tokens": 256,
            "temperature": 0.3,
            "system": "respond in pirate speak",
        },
    )

    call = fake_claude.calls[-1]
    assert call["model"] == "claude-haiku-4-5-20251001"
    assert call["max_tokens"] == 256
    assert call["temperature"] == 0.3
    assert call["system"] == "respond in pirate speak"
