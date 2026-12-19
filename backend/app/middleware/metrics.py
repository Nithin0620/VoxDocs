"""HTTP request metrics middleware."""
import time

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from app import config
from app.utils.metrics import CONTENT_TYPE_LATEST, increment, observe


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not config.METRICS_ENABLED:
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        labels = {
            "method": request.method,
            "path": path,
            "status": str(response.status_code),
        }
        increment("voxdocs_http_requests_total", labels)
        observe("voxdocs_http_request_duration_seconds", labels, time.perf_counter() - start)
        if request.url.path == "/metrics":
            response.headers["content-type"] = CONTENT_TYPE_LATEST
        return response
