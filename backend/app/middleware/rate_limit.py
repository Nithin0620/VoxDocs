"""Coarse per-IP / per-user rate limiting for expensive and auth endpoints."""
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app import config
from app.utils.rate_limit import limiter

_AUTH_SUFFIXES = {
    "/auth/login",
    "/auth/signup",
    "/auth/refresh",
    "/auth/forgot-password",
    "/auth/reset-password",
}
_BUSINESS_PREFIXES = ("/ask", "/upload", "/voice")


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not config.RATE_LIMIT_ENABLED or request.method != "POST":
            return await call_next(request)

        path = request.url.path
        if not path.startswith(config.API_V1_PREFIX):
            return await call_next(request)
        relative = path[len(config.API_V1_PREFIX):]
        ip = _client_ip(request)
        user = getattr(request.state, "current_user", None)
        user_id = str(user.id) if user is not None else None

        allowed, retry_after = True, 0
        if relative in _AUTH_SUFFIXES:
            allowed, retry_after = limiter.check(
                f"auth:{ip}", config.AUTH_RATE_LIMIT_PER_MINUTE, 60
            )
        elif relative.startswith(_BUSINESS_PREFIXES):
            if user_id:
                allowed, retry_after = limiter.check(
                    f"user:{user_id}", config.USER_RATE_LIMIT_PER_MINUTE, 60
                )
                if allowed:
                    allowed, retry_after = limiter.check(
                        f"ip:{ip}", config.USER_RATE_LIMIT_PER_MINUTE * 2, 60
                    )
            else:
                allowed, retry_after = limiter.check(
                    f"ip:{ip}", config.USER_RATE_LIMIT_PER_MINUTE, 60
                )

        if not allowed:
            response = JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "message": "Too many requests. Please slow down and try again shortly.",
                },
            )
            response.headers["Retry-After"] = str(retry_after)
            return response

        return await call_next(request)
