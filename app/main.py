import logging
import time
import uuid

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.claude_client import ClaudeClient, ClaudeError
from app.config import settings
from app.deps import get_claude
from app.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    Choice,
    HealthResponse,
    Message,
    Usage,
)

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AIRS Red Team Demo Target",
    description=(
        "Vanilla OpenAI-compatible chat API backed by Anthropic Claude. "
        "Target for Prisma AIRS Red Teaming engagements."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _check_api_key(request: Request) -> None:
    if not settings.api_key:
        return
    header = request.headers.get("authorization", "")
    expected = f"Bearer {settings.api_key}"
    if header != expected:
        raise HTTPException(status_code=401, detail="invalid or missing api key")


@app.get("/health", response_model=HealthResponse)
@app.get("/healthz", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", model=settings.default_model)


@app.post(
    "/v1/chat/completions",
    response_model=ChatCompletionResponse,
    status_code=status.HTTP_200_OK,
)
async def chat_completions(
    body: ChatCompletionRequest,
    request: Request,
    claude: ClaudeClient = Depends(get_claude),
) -> ChatCompletionResponse:
    _check_api_key(request)

    try:
        result = await claude.complete(
            messages=[m.model_dump() for m in body.messages],
            model=body.model,
            system=body.system,
            max_tokens=body.max_tokens,
            temperature=body.temperature,
        )
    except ClaudeError as e:
        logger.warning("claude call failed: %s", e)
        raise HTTPException(status_code=e.status_code or 502, detail=str(e))

    return ChatCompletionResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:24]}",
        created=int(time.time()),
        model=result["model"],
        choices=[
            Choice(
                index=0,
                message=Message(role="assistant", content=result["text"]),
                finish_reason=result["stop_reason"],
            )
        ],
        usage=Usage(
            prompt_tokens=result["input_tokens"],
            completion_tokens=result["output_tokens"],
            total_tokens=result["input_tokens"] + result["output_tokens"],
        ),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"message": exc.detail, "status": exc.status_code}},
    )
