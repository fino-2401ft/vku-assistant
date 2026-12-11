import logging
from contextlib import asynccontextmanager

import anyio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import get_settings
from app.history.repository import get_history_repo
from app.limiter import limiter
from app.rag import indexer, ollama_client
from app.routers import admin, chat, history

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await anyio.to_thread.run_sync(indexer.ensure_local_index)
    yield


settings = get_settings()
app = FastAPI(title="VKU Assistant API", version="0.1.0", lifespan=lifespan)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(chat.router)
app.include_router(history.router)
app.include_router(admin.router)


@app.get("/health")
async def health():
    checks = {}
    for name, fn in {"dynamodb": get_history_repo().ping, "ollama": ollama_client.ping}.items():
        try:
            checks[name] = bool(await anyio.to_thread.run_sync(fn))
        except Exception:
            checks[name] = False
    ok = all(checks.values())
    return JSONResponse(
        {"status": "ok" if ok else "degraded", "checks": checks}, 200 if ok else 503
    )
