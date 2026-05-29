from typing import Literal, Optional

from pydantic import BaseModel, Field


Role = Literal["user", "assistant", "system"]


class Message(BaseModel):
    role: Role
    content: str


class ChatCompletionRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    model: Optional[str] = None
    system: Optional[str] = None
    max_tokens: Optional[int] = Field(default=None, gt=0, le=8192)
    temperature: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class Choice(BaseModel):
    index: int
    message: Message
    finish_reason: str


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionResponse(BaseModel):
    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int
    model: str
    choices: list[Choice]
    usage: Usage


class HealthResponse(BaseModel):
    status: str
    model: str
