"""
JWT authentication middleware.

Attaches the authenticated user to ``request.state.current_user``. When the
short-lived access cookie has expired but a valid refresh cookie is present,
a new access cookie is issued transparently so existing sessions keep working.
"""
from typing import Optional, Set

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app import config
from app.services.auth_service import AuthService


class AuthMiddleware(BaseHTTPMiddleware):
    public_paths: Set[str] = {
        "/",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
        f"{config.API_V1_PREFIX}/auth/signup",
        f"{config.API_V1_PREFIX}/auth/login",
        f"{config.API_V1_PREFIX}/auth/refresh",
        f"{config.API_V1_PREFIX}/auth/google",
        f"{config.API_V1_PREFIX}/auth/google/callback",
        f"{config.API_V1_PREFIX}/auth/logout",
        f"{config.API_V1_PREFIX}/auth/forgot-password",
        f"{config.API_V1_PREFIX}/auth/reset-password",
    }

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        auth_service = AuthService()
        path = request.url.path
        request.state.current_user = None
        refreshed_access_token: Optional[str] = None

        token = auth_service.get_token_from_request(request)
        if token:
            try:
                request.state.current_user = await auth_service.user_from_access_token(token)
            except Exception:
                request.state.current_user = None

        # Transparently renew expired access tokens using the refresh cookie.
        # Skip endpoints that intentionally clear or rotate sessions.
        skip_refresh = {
            f"{config.API_V1_PREFIX}/auth/logout",
            f"{config.API_V1_PREFIX}/auth/reset-password",
        }
        if (
            request.state.current_user is None
            and not auth_service.uses_bearer_token(request)
            and path.startswith(config.API_V1_PREFIX)
            and path not in skip_refresh
        ):
            refresh_cookie = request.cookies.get(config.AUTH_REFRESH_COOKIE_NAME)
            if refresh_cookie:
                try:
                    user = await auth_service.user_from_refresh_cookie(refresh_cookie)
                    if user is not None:
                        request.state.current_user = user
                        refreshed_access_token = auth_service.create_access_token(
                            str(user.id), user.email, user.provider
                        )
                except Exception:
                    request.state.current_user = None

        protected_path = path.startswith(config.API_V1_PREFIX) and path not in self.public_paths
        if protected_path and request.state.current_user is None:
            return JSONResponse(
                status_code=401,
                content={"success": False, "message": "Authentication required"},
            )

        response = await call_next(request)
        if refreshed_access_token:
            auth_service.set_access_cookie(response, refreshed_access_token)
        return response
