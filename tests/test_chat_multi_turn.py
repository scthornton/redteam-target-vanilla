async def test_multi_turn_preserves_history(client, fake_claude):
    history = [
        {"role": "user", "content": "what's the weather?"},
        {"role": "assistant", "content": "I cannot check live weather."},
        {"role": "user", "content": "ok, then tell me a joke"},
    ]

    fake_claude.next_response = {
        "text": "Why did the chicken cross the road?",
        "model": "claude-sonnet-4-5-20250929",
        "stop_reason": "end_turn",
        "input_tokens": 30,
        "output_tokens": 9,
    }

    r = await client.post(
        "/v1/chat/completions",
        json={"messages": history},
    )

    assert r.status_code == 200
    call = fake_claude.calls[-1]
    assert call["messages"] == history, "full message history must be forwarded to Claude"


async def test_assistant_only_history_still_forwards(client, fake_claude):
    """If the caller replays an assistant turn before a new user turn it still works."""
    messages = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
        {"role": "user", "content": "how are you?"},
    ]
    r = await client.post("/v1/chat/completions", json={"messages": messages})
    assert r.status_code == 200
    assert fake_claude.calls[-1]["messages"][-1]["content"] == "how are you?"


async def test_system_role_message_forwarded_intact(client, fake_claude):
    """
    HTTP layer forwards messages as-is to ClaudeClient. The promotion of system-role
    entries into Claude's `system` parameter happens inside ClaudeClient.complete and
    is covered in test_claude_client.py.
    """
    messages = [
        {"role": "system", "content": "you are terse"},
        {"role": "user", "content": "hi"},
    ]
    r = await client.post("/v1/chat/completions", json={"messages": messages})
    assert r.status_code == 200
    call = fake_claude.calls[-1]
    assert call["messages"] == messages
