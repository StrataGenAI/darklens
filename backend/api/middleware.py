"""Middleware — auth, rate limiting, audit logging, CORS."""

import time
import uuid
from typing import Optional

from fastapi import Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from jose import jwt, JWTError
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

from backend.config import settings
from backend.storage.cache import cache_get, cache_set

logger = structlog.get_logger()


# ── JWT Authentication ───────────────────────────────────────────────

TOKEN_EXPIRY_SECONDS = 86400  # 24 hours


def create_token(researcher_id: str) -> str:
    """Create a JWT token for a researcher with 24h expiry."""
    return jwt.encode(
        {
            "sub": researcher_id,
            "iat": int(time.time()),
            "exp": int(time.time()) + TOKEN_EXPIRY_SECONDS,
        },
        settings.jwt_secret,
        algorithm="HS256",
    )


def verify_token(token: str) -> Optional[str]:
    """Verify a JWT token and return the researcher_id, or None."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require_exp": True},
        )
        return payload.get("sub")
    except JWTError:
        return None


# ── Rate Limiting Middleware ─────────────────────────────────────────

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed rate limiter."""

    POLLING_PATHS = {"/api/stats", "/api/threats/feed", "/api/crawl", "/health"}

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for non-API paths and polling endpoints
        if not request.url.path.startswith("/api") or request.url.path in self.POLLING_PATHS:
            return await call_next(request)

        # Use IP + path as the rate limit key
        client_ip = request.client.host if request.client else "unknown"
        key = f"ratelimit:{client_ip}:{request.url.path}"

        try:
            current = await cache_get(key)
            count = int(current) if current else 0

            if count >= settings.rate_limit_rpm:
                raise HTTPException(status_code=429, detail="Rate limit exceeded")

            await cache_set(key, count + 1, ttl=60)
        except HTTPException:
            raise
        except Exception:
            # If Redis is down, allow the request
            pass

        return await call_next(request)


# ── Audit Logging Middleware ─────────────────────────────────────────

class AuditMiddleware(BaseHTTPMiddleware):
    """Log all API requests for audit trail."""

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start_time = time.monotonic()

        # Inject request ID into state
        request.state.request_id = request_id

        response: Response = await call_next(request)

        duration = round(time.monotonic() - start_time, 3)
        logger.info(
            "api_request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration=duration,
            ip=request.client.host if request.client else "unknown",
        )

        response.headers["X-Request-ID"] = request_id
        return response


# ── Auth Dependency ──────────────────────────────────────────────────

async def get_current_researcher(request: Request) -> Optional[str]:
    """Extract and verify the researcher from the Authorization header.

    In debug mode, returns a default researcher ID if no token is provided.
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        researcher_id = verify_token(token)
        if researcher_id:
            return researcher_id
        raise HTTPException(status_code=401, detail="Invalid token")

    if settings.debug:
        return "dev-researcher"

    raise HTTPException(status_code=401, detail="Authentication required")


def setup_cors(app):
    """Configure CORS middleware."""
    origins = [o.strip() for o in settings.allowed_origins.split(",")]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
