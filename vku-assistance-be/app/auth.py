"""Verify Cognito access tokens (JWT) sent by the frontend."""

from dataclasses import dataclass, field
from functools import lru_cache

import jwt
from fastapi import HTTPException, Request, status

from app.config import get_settings


@dataclass
class User:
    id: str  # Cognito `sub`
    username: str = ""
    groups: list[str] = field(default_factory=list)

    @property
    def is_admin(self) -> bool:
        return "admin" in self.groups


@lru_cache
def _jwks_client() -> jwt.PyJWKClient:
    s = get_settings()
    return jwt.PyJWKClient(f"{s.cognito_issuer}/.well-known/jwks.json", cache_keys=True)


def verify_token(token: str) -> User:
    s = get_settings()
    try:
        signing_key = _jwks_client().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=s.cognito_issuer,
            options={"require": ["exp", "iss", "sub", "token_use"]},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token") from exc

    # Access tokens carry `client_id` instead of `aud`.
    if claims.get("token_use") != "access" or claims.get("client_id") != s.cognito_client_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")

    return User(
        id=claims["sub"],
        username=claims.get("username", ""),
        groups=claims.get("cognito:groups", []),
    )


def get_current_user(request: Request) -> User:
    """FastAPI dependency. Sync on purpose: JWKS fetch runs in the threadpool."""
    s = get_settings()
    if s.auth_disabled:
        user = User(id="dev-user", username="dev", groups=["admin"])
    else:
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
        user = verify_token(token)
    request.state.user_id = user.id  # used by the rate limiter
    return user


def require_admin(request: Request) -> User:
    user = get_current_user(request)
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin only")
    return user
