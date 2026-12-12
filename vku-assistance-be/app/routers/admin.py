"""Admin endpoints (Cognito group `admin`)."""

import logging
import threading

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.auth import User, require_admin
from app.config import get_settings
from app.rag import indexer, loader

router = APIRouter(prefix="/api/admin", tags=["admin"])
log = logging.getLogger(__name__)
_lock = threading.Lock()


def _reindex() -> None:
    try:
        indexer.build_index(loader.load_s3())
        indexer.upload_snapshot()
    except Exception:
        log.exception("reindex failed; the previous index stays in use")
    finally:
        _lock.release()


@router.post("/reindex", status_code=status.HTTP_202_ACCEPTED)
async def reindex(background: BackgroundTasks, user: User = Depends(require_admin)):
    if not get_settings().s3_bucket:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "S3_BUCKET is not configured")
    if not _lock.acquire(blocking=False):
        raise HTTPException(status.HTTP_409_CONFLICT, "Reindex already running")
    background.add_task(_reindex)
    return {"status": "started"}
