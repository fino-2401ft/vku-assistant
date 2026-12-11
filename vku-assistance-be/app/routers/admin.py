"""Admin endpoints (Cognito group `admin`)."""

from fastapi import APIRouter, Depends, status

from app.auth import User, require_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/reindex", status_code=status.HTTP_202_ACCEPTED)
async def reindex(user: User = Depends(require_admin)):
    # TODO(RAG): run load_s3 -> build_index -> upload_snapshot in a background thread (with a lock)
    return {"status": "not_implemented"}
