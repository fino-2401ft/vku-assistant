"""Chat history of the current user (one conversation per user, never deleted)."""

import anyio
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import User, get_current_user
from app.history.models import FeedbackRequest, HistoryPage
from app.history.repository import MessageNotFound, get_history_repo

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=HistoryPage)
async def get_history(
    cursor: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=30, ge=1, le=100),
    user: User = Depends(get_current_user),
):
    """Newest first. Pass `nextCursor` from the previous page to load older messages."""
    return await anyio.to_thread.run_sync(get_history_repo().list_messages, user.id, limit, cursor)


@router.post("/{message_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def feedback(message_id: str, body: FeedbackRequest, user: User = Depends(get_current_user)):
    try:
        await anyio.to_thread.run_sync(
            get_history_repo().set_feedback, user.id, message_id, body.value
        )
    except MessageNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found") from exc
