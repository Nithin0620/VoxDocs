"""
Authentication routes for local login/signup, Google OAuth, token refresh,
and password reset.
"""
from urllib.parse import quote

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse

from app import config
from app.db.models import User
from app.dependencies.auth import get_auth_service, get_current_user
from app.models.auth_models import (
    AuthResponse,
    AuthUserResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutResponse,
    MeResponse,
    MessageResponse,
    ResetPasswordRequest,
    SignupRequest,
)
from app.services.auth_service import AuthService
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

GENERIC_RESET_MESSAGE = (
    "If an account exists for that email, a password reset link has been sent."
)


def _serialize_user(user) -> AuthUserResponse:
    return AuthUserResponse(**AuthService().serialize_user(user))


def _build_auth_response(user, message: str) -> AuthResponse:
    return AuthResponse(
        success=True,
        message=message,
        user=_serialize_user(user),
    )


def _build_reset_url(token: str) -> str:
    separator = "&" if "?" in config.PASSWORD_RESET_URL else "?"
    return f"{config.PASSWORD_RESET_URL}{separator}token={quote(token)}"


@router.post("/signup", response_model=AuthResponse)
async def signup(
    payload: SignupRequest,
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    user = await auth_service.create_local_user(payload.name, payload.email, payload.password)
    await auth_service.start_session(response, user, request)
    return _build_auth_response(user, "Account created successfully")


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    user = await auth_service.authenticate_local_user(payload.email, payload.password)
    await auth_service.start_session(response, user, request)
    return _build_auth_response(user, "Login successful")


@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    user = await auth_service.refresh_session(response, request)
    return _build_auth_response(user, "Session refreshed")


@router.get("/google")
async def google_login(auth_service: AuthService = Depends(get_auth_service)):
    authorization_url, state = auth_service.get_google_authorization_url()
    response = RedirectResponse(url=authorization_url, status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key=config.GOOGLE_OAUTH_STATE_COOKIE,
        value=state,
        httponly=True,
        secure=config.AUTH_COOKIE_SECURE,
        samesite=config.AUTH_COOKIE_SAMESITE,  # type: ignore[arg-type]
        max_age=600,
        path="/",
    )
    return response


@router.get("/google/callback")
async def google_callback(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
):
    error = request.query_params.get("error")
    if error:
        redirect_url = f"{config.FRONTEND_URL}/login?error={quote(error)}"
        return RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)

    state = request.query_params.get("state")
    stored_state = request.cookies.get(config.GOOGLE_OAUTH_STATE_COOKIE)
    if not state or not stored_state or state != stored_state:
        redirect_url = f"{config.FRONTEND_URL}/login?error={quote('Google sign-in could not be verified')}"
        return RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)

    try:
        user_info = await auth_service.fetch_google_user_info(str(request.url), state)
        user = await auth_service.create_or_update_google_user(user_info)

        redirect_response = RedirectResponse(
            url=f"{config.FRONTEND_URL}/auth/callback?status=success",
            status_code=status.HTTP_302_FOUND,
        )
        await auth_service.start_session(redirect_response, user, request)
        redirect_response.delete_cookie(config.GOOGLE_OAUTH_STATE_COOKIE, path="/")
        return redirect_response
    except HTTPException as exc:
        redirect_url = f"{config.FRONTEND_URL}/login?error={quote(str(exc.detail))}"
        return RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)


@router.get("/me", response_model=MeResponse)
async def me(
    request: Request, current_user=Depends(get_current_user)
) -> MeResponse:
    request.state.current_user = current_user
    return MeResponse(success=True, user=_serialize_user(current_user))


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    try:
        access_token = auth_service.get_token_from_request(request)
        if access_token:
            await auth_service.revoke_access_token(access_token)
        await auth_service.revoke_refresh_token(
            request.cookies.get(config.AUTH_REFRESH_COOKIE_NAME)
        )
    except Exception as exc:  # always clear cookies, even if revocation fails
        logger.warning("Token revocation failed during logout: %s", exc)
    auth_service.clear_auth_cookies(response)
    response.delete_cookie(config.GOOGLE_OAUTH_STATE_COOKIE, path="/")
    return LogoutResponse(success=True, message="Logged out successfully")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    normalized_email = str(payload.email).lower().strip()
    user = await User.find_one(User.email == normalized_email)
    if user:
        raw_token = await auth_service.create_password_reset_token(
            user, requested_by_ip=request.client.host if request.client else None
        )
        email_service = EmailService()
        await email_service.send_password_reset(user.email, _build_reset_url(raw_token))

    # Always return the same response to avoid account enumeration.
    return MessageResponse(success=True, message=GENERIC_RESET_MESSAGE)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    await auth_service.reset_password(payload.token, payload.new_password)
    auth_service.clear_auth_cookies(response)
    return MessageResponse(
        success=True,
        message="Password updated. Please sign in with your new password.",
    )
