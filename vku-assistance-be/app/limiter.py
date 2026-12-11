from slowapi import Limiter
from starlette.requests import Request


def _key(request: Request) -> str:
    # Per user when authenticated (set by auth dependency), else per client IP (behind nginx).
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"user:{user_id}"
    forwarded = request.headers.get("X-Forwarded-For", "")
    ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    return f"ip:{ip}"


limiter = Limiter(key_func=_key)
