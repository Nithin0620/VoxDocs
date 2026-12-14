"""Security headers, request IDs, and Origin-based CSRF protection."""
import logging
import time
import uuid
from urllib.parse import urlparse

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app import config
from app.utils.logging_context import request_id_ctx

logger = logging.getLogger(__name__)

_DOCS_PATHS = {"/docs", "/redoc", "/openapi.json"}
_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

_API_CSP = (
    "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request_id = "".join(ch for ch in request_id if ch.isalnum() or ch in "-_")[:64] or uuid.uuid4().hex
        token = request_id_ctx.set(request_id)
        request.state.request_id = request_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)
        response.headers["X-Request-ID"] = request_id
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if not config.SECURITY_HEADERS_ENABLED:
            return response

        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        headers.setdefault("Permissions-Policy", "camera=(), geolocation=(), microphone=(self)")
        headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")

        if request.url.path.startswith(config.API_V1_PREFIX):
            headers.setdefault("Content-Security-Policy", _API_CSP)

        if request.url.path not in _DOCS_PATHS:
            headers.setdefault("Cache-Control", "no-store")

        if config.APP_ENV == "production" or request.url.scheme == "https":
            headers.setdefault(
                "Strict-Transport-Security",
                f"max-age={config.HSTS_SECONDS}; includeSubDomains",
            )
        return response


def _normalize_origin(value: str) -> str:
    parsed = urlparse(value)
    return f"{parsed.scheme}://{parsed.netloc}".lower()


class CSRFMiddleware(BaseHTTPMiddleware):
    """Reject cross-site state-changing requests that carry cookie auth.

    Bearer-token clients are exempt (they are not vulnerable to CSRF because
    the credential is not attached automatically by the browser).
    """

    async def dispatch(self, request: Request, call_next):
        if (
            not config.CSRF_ORIGIN_CHECK
            or request.method not in _UNSAFE_METHODS
            or not request.url.path.startswith(config.API_V1_PREFIX)
        ):
            return await call_next(request)

        if request.headers.get("Authorization", "").startswith("Bearer "):
            return await call_next(request)

        allowed = {_normalize_origin(origin) for origin in config.ALLOWED_ORIGINS}
        allowed.add(_normalize_origin(str(request.base_url)))

        origin = request.headers.get("origin")
        referer = request.headers.get("referer")
        candidate = origin or (referer and _normalize_origin(referer))
        if candidate:
            candidate = _normalize_origin(candidate)
            if candidate not in allowed:
                logger.warning("Blocked cross-origin request to %s from %s", request.url.path, candidate)
                return JSONResponse(
                    status_code=403,
                    content={"success": False, "message": "Cross-origin request blocked"},
                )

        return await call_next(request)
