"""Security helpers: API key check, rate limiting, request size limit."""

import secrets
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request, Security, status
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from starlette.middleware.base import BaseHTTPMiddleware

from app.core import config

# The dashboard sends the admin key in this header: X-API-Key: <key>
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Security(api_key_header)) -> None:
    """Allow the request only when it carries the correct admin API key."""

    # compare_digest avoids leaking the key through response timing.
    if not api_key or not secrets.compare_digest(api_key, config.ADMIN_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key.",
        )


class RateLimiter:
    """
    Simple in-memory rate limiter.

    Remembers the times of recent requests for each client IP address and
    refuses new ones once the limit for the last 60 seconds is reached.
    """

    def __init__(self, max_requests_per_minute: int):
        self.max_requests = max_requests_per_minute
        self.window_seconds = 60
        self.requests = defaultdict(deque)
        self.lock = Lock()

    def __call__(self, request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()

        with self.lock:
            history = self.requests[client_ip]

            # Forget requests older than the time window.
            while history and now - history[0] > self.window_seconds:
                history.popleft()

            if len(history) >= self.max_requests:
                retry_after = int(self.window_seconds - (now - history[0])) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please slow down.",
                    headers={"Retry-After": str(retry_after)},
                )

            history.append(now)

    def reset(self) -> None:
        """Forget all recorded requests (used by tests)."""
        with self.lock:
            self.requests.clear()


check_rate_limit = RateLimiter(config.CHECK_RATE_LIMIT_PER_MINUTE)
admin_rate_limit = RateLimiter(config.ADMIN_RATE_LIMIT_PER_MINUTE)


class SecurityMiddleware(BaseHTTPMiddleware):
    """Reject oversized requests and add basic security headers."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")

        # Bodies without a declared size could be of any length.
        if "chunked" in request.headers.get("transfer-encoding", "").lower():
            return JSONResponse(
                status_code=411,
                content={"detail": "Content-Length header is required."},
            )

        if content_length is not None:
            if not content_length.isdigit():
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header."},
                )
            if int(content_length) > config.MAX_REQUEST_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request body is too large."},
                )

        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
