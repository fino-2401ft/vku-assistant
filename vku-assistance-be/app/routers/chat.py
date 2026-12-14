"""POST /api/chat — stream the answer as Server-Sent Events and persist both messages.

SSE events:
    meta    {"userMessageId": str}
    token   {"t": str}
    sources {"sources": [{"source", "section"}]}
    done    {"assistantMessageId": str, "latencyMs": int}
    error   {"message": str}
"""

import json
import logging
import time

import anyio
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, field_validator
from sse_starlette.sse import EventSourceResponse

from app.auth import User, get_current_user
from app.config import get_settings
from app.history.repository import get_history_repo
from app.limiter import limiter
from app.rag.pipeline import RagResult, answer_stream

router = APIRouter(prefix="/api", tags=["chat"])
log = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def _check(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Message is empty")
        if len(v) > get_settings().max_message_chars:
            raise ValueError("Message is too long")
        return v


def _sse(event: str, data: dict) -> dict:
    return {"event": event, "data": json.dumps(data, ensure_ascii=False)}


@router.post("/chat")
@limiter.limit(lambda: get_settings().rate_limit)
async def chat(request: Request, body: ChatRequest, user: User = Depends(get_current_user)):
    s = get_settings()
    repo = get_history_repo()

    history = await anyio.to_thread.run_sync(
        repo.recent_messages, user.id, s.history_context_messages
    )
    user_msg = await anyio.to_thread.run_sync(repo.add_message, user.id, "user", body.message)

    async def events():
        yield _sse("meta", {"userMessageId": user_msg.messageId})
        parts: list[str] = []
        result = RagResult()
        started = time.monotonic()
        completed = False
        try:
            async for token in answer_stream(body.message, history, result):
                parts.append(token)
                yield _sse("token", {"t": token})
            completed = True
        except Exception:  # LLM/retrieval failure: tell the client, keep what we have
            log.exception("chat generation failed")
            yield _sse("error", {"message": "The assistant is temporarily unavailable."})
        finally:
            # Save even if the client disconnected mid-stream (shield from cancellation).
            latency = int((time.monotonic() - started) * 1000)
            log.info(
                "answer latency_ms=%d llm=%s prompt_tokens=%s output_tokens=%s completed=%s",
                latency,
                bool(result.llm),
                result.llm.get("prompt_eval_count", 0),
                result.llm.get("eval_count", 0),
                completed,
            )
            content = "".join(parts).strip()
            saved = None
            if content:
                with anyio.CancelScope(shield=True):
                    saved = await anyio.to_thread.run_sync(
                        lambda: repo.add_message(
                            user.id,
                            "assistant",
                            content,
                            sources=result.sources,
                            latency_ms=latency,
                            truncated=not completed,
                        )
                    )
        if completed and saved:
            yield _sse("sources", {"sources": result.sources})
            yield _sse("done", {"assistantMessageId": saved.messageId, "latencyMs": latency})

    return EventSourceResponse(events(), ping=15)
