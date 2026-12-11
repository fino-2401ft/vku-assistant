from typing import Literal

from pydantic import BaseModel, Field


class Source(BaseModel):
    source: str
    section: str = ""


class Message(BaseModel):
    messageId: str
    role: Literal["user", "assistant"]
    content: str
    createdAt: str
    sources: list[Source] = Field(default_factory=list)
    latencyMs: int | None = None
    truncated: bool = False
    feedback: Literal["up", "down"] | None = None


class HistoryPage(BaseModel):
    messages: list[Message]  # newest first
    nextCursor: str | None = None


class FeedbackRequest(BaseModel):
    value: Literal["up", "down"]
