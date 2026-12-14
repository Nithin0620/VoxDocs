"""
Authentication dependencies for protected routes.
"""
from fastapi import Depends, Request

from app.db.models import User
from app.services.auth_service import AuthService


def get_auth_service() -> AuthService:
    return AuthService()


async def get_current_user(request: Request, auth_service: AuthService = Depends(get_auth_service)):
    return await auth_service.get_current_user(request)


async def require_current_user(request: Request, auth_service: AuthService = Depends(get_auth_service)):
    return await auth_service.get_current_user(request)


async def get_tenant_scope(
    current_user: User = Depends(require_current_user),
) -> str:
    """Resolve the authenticated tenant id used to scope every data access.

    Services must never receive a tenant id from a request body/query; it always
    comes from the authenticated session via this dependency.
    """
    return str(current_user.id)
