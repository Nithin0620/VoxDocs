"""
Authentication service for local and Google OAuth flows.

Access tokens are short-lived JWTs; refresh tokens are rotating, hashed,
httpOnly cookies backed by MongoDB. Logout and password changes revoke tokens.
"""
import asyncio
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

import bcrypt
from fastapi import HTTPException, Request, Response, status
from google_auth_oauthlib.flow import Flow
import jwt
from jwt.exceptions import PyJWTError as JWTError
from pydantic import EmailStr

from app import config
from app.db.models import PasswordResetToken, RefreshToken, RevokedToken, User
from app.utils.security import (
    as_aware,
    generate_token,
    hash_token,
    tokens_equal,
    utcnow,
    validate_password,
)

logger = logging.getLogger(__name__)

ACCESS_TOKEN_TYPE = "access"


class AuthService:
    """Encapsulates password hashing, JWTs, refresh rotation, and Google OAuth."""

    # === Passwords ===
    def hash_password(self, password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    def verify_password(self, plain_password: str, password_hash: Optional[str]) -> bool:
        if not password_hash:
            return False
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))

    # === Access tokens ===
    def create_access_token(self, user_id: str, email: str, provider: str) -> str:
        now = utcnow()
        expires_at = now + timedelta(minutes=config.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        payload = {
            "sub": user_id,
            "email": email,
            "provider": provider,
            "type": ACCESS_TOKEN_TYPE,
            "iss": config.JWT_ISSUER,
            "jti": uuid.uuid4().hex,
            "iat": now,
            "exp": expires_at,
        }
        return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)

    def decode_access_token(self, token: str) -> Dict[str, Any]:
        try:
            return jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
        except JWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token",
            ) from exc

    async def _user_from_payload(self, payload: Dict[str, Any]) -> User:
        if payload.get("type") != ACCESS_TOKEN_TYPE:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

        jti = payload.get("jti")
        if not jti:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        if await RevokedToken.find_one(RevokedToken.jti == jti):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")

        user = await self.get_user_by_id(payload.get("sub"))
        changed_at = as_aware(user.password_changed_at)
        issued_at = payload.get("iat")
        if changed_at and isinstance(issued_at, (int, float)):
            issued = datetime.fromtimestamp(issued_at, tz=timezone.utc)
            # JWT iat has second precision; allow a 1s grace window.
            if issued + timedelta(seconds=1) < changed_at:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session expired after a password change",
                )
        return user

    async def user_from_access_token(self, token: str) -> User:
        return await self._user_from_payload(self.decode_access_token(token))

    async def revoke_access_token(self, token: str) -> None:
        """Add an access token's jti to the denylist until it would expire."""
        try:
            payload = jwt.decode(
                token,
                config.JWT_SECRET_KEY,
                algorithms=[config.JWT_ALGORITHM],
                options={"verify_exp": False},
            )
        except JWTError:
            return
        jti = payload.get("jti")
        expires_at = payload.get("exp")
        if not jti or not isinstance(expires_at, (int, float)):
            return
        try:
            await RevokedToken(
                jti=jti,
                user_id=payload.get("sub"),
                expires_at=datetime.fromtimestamp(expires_at, tz=timezone.utc).replace(tzinfo=None),
            ).insert()
        except Exception:
            logger.debug("Access token already revoked: %s", jti)

    # === Refresh tokens ===
    async def create_refresh_token(self, user: User, request: Optional[Request] = None) -> str:
        jti = uuid.uuid4().hex
        secret = generate_token(48)
        cookie_value = f"{jti}.{secret}"
        user_agent = None
        if request is not None:
            user_agent = (request.headers.get("user-agent") or "")[:300] or None

        token = RefreshToken(
            user_id=str(user.id),
            jti=jti,
            token_hash=hash_token(cookie_value),
            expires_at=utcnow().replace(tzinfo=None)
            + timedelta(days=config.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
            user_agent=user_agent,
        )
        await token.save()
        return cookie_value

    async def _valid_refresh(self, cookie_value: Optional[str]) -> Optional[RefreshToken]:
        if not cookie_value or "." not in cookie_value:
            return None
        jti, _ = cookie_value.split(".", 1)
        token = await RefreshToken.find_one(RefreshToken.jti == jti)
        if not token:
            return None
        if token.revoked_at is not None:
            return None
        expires_at = as_aware(token.expires_at)
        if expires_at is None or expires_at <= utcnow():
            return None
        if not tokens_equal(token.token_hash, hash_token(cookie_value)):
            return None
        return token

    async def user_from_refresh_cookie(self, cookie_value: Optional[str]) -> Optional[User]:
        token = await self._valid_refresh(cookie_value)
        if not token:
            return None
        try:
            return await User.get(token.user_id)
        except Exception:
            return None

    async def rotate_refresh_token(
        self, cookie_value: Optional[str], request: Optional[Request] = None
    ) -> Tuple[User, str]:
        token = await self._valid_refresh(cookie_value)
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is invalid or expired",
            )
        try:
            user = await User.get(token.user_id)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
            ) from exc
        if not isinstance(user, User):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
            )

        new_cookie = await self.create_refresh_token(user, request)
        new_jti = new_cookie.split(".", 1)[0]
        token.revoked_at = utcnow().replace(tzinfo=None)
        token.replaced_by = new_jti
        await token.save()
        return user, new_cookie

    async def revoke_refresh_token(self, cookie_value: Optional[str]) -> None:
        token = await self._valid_refresh(cookie_value)
        if token:
            token.revoked_at = utcnow().replace(tzinfo=None)
            await token.save()

    async def revoke_all_refresh_tokens(self, user_id: str) -> None:
        tokens = await RefreshToken.find(
            RefreshToken.user_id == user_id, RefreshToken.revoked_at == None  # noqa: E711
        ).to_list()
        now = utcnow().replace(tzinfo=None)
        for token in tokens:
            token.revoked_at = now
            await token.save()

    # === Cookies ===
    def set_access_cookie(self, response: Response, token: str) -> None:
        response.set_cookie(
            key=config.AUTH_COOKIE_NAME,
            value=token,
            httponly=True,
            secure=config.AUTH_COOKIE_SECURE,
            samesite=config.AUTH_COOKIE_SAMESITE,  # type: ignore[arg-type]
            max_age=config.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
            domain=config.AUTH_COOKIE_DOMAIN,
        )

    def set_refresh_cookie(self, response: Response, cookie_value: str) -> None:
        response.set_cookie(
            key=config.AUTH_REFRESH_COOKIE_NAME,
            value=cookie_value,
            httponly=True,
            secure=config.AUTH_COOKIE_SECURE,
            samesite=config.AUTH_COOKIE_SAMESITE,  # type: ignore[arg-type]
            max_age=config.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400,
            path=config.AUTH_REFRESH_COOKIE_PATH,
            domain=config.AUTH_COOKIE_DOMAIN,
        )

    def clear_auth_cookies(self, response: Response) -> None:
        response.delete_cookie(
            config.AUTH_COOKIE_NAME, path="/", domain=config.AUTH_COOKIE_DOMAIN
        )
        response.delete_cookie(
            config.AUTH_REFRESH_COOKIE_NAME,
            path=config.AUTH_REFRESH_COOKIE_PATH,
            domain=config.AUTH_COOKIE_DOMAIN,
        )

    async def start_session(self, response: Response, user: User, request: Request) -> str:
        """Issue an access cookie + rotating refresh cookie and return the access token."""
        access = self.create_access_token(str(user.id), user.email, user.provider)
        refresh = await self.create_refresh_token(user, request)
        self.set_access_cookie(response, access)
        self.set_refresh_cookie(response, refresh)
        return access

    async def refresh_session(
        self, response: Response, request: Request
    ) -> User:
        cookie_value = request.cookies.get(config.AUTH_REFRESH_COOKIE_NAME)
        user, new_refresh = await self.rotate_refresh_token(cookie_value, request)
        self.set_access_cookie(
            response, self.create_access_token(str(user.id), user.email, user.provider)
        )
        self.set_refresh_cookie(response, new_refresh)
        return user

    # === Google OAuth ===
    def get_client_config(self) -> Dict[str, Dict[str, str]]:
        if not config.GOOGLE_CLIENT_ID or not config.GOOGLE_CLIENT_SECRET:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google OAuth is not configured",
            )

        return {
            "web": {
                "client_id": config.GOOGLE_CLIENT_ID,
                "project_id": "voxdocs",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": config.GOOGLE_CLIENT_SECRET,
                "redirect_uris": [config.GOOGLE_REDIRECT_URI],  # type: ignore[dict-item]
            }
        }

    def build_google_flow(self, state: Optional[str] = None) -> Flow:
        flow = Flow.from_client_config(
            self.get_client_config(),
            scopes=config.GOOGLE_SCOPES,
            state=state,
        )
        flow.redirect_uri = config.GOOGLE_REDIRECT_URI
        return flow

    def get_google_authorization_url(self) -> Tuple[str, str]:
        flow = self.build_google_flow()
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        return authorization_url, state

    def _fetch_google_user_info_sync(self, request_url: str, state: str) -> Dict[str, Any]:
        flow = self.build_google_flow(state=state)
        flow.fetch_token(authorization_response=request_url)

        if not flow.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google authentication failed",
            )

        session = flow.authorized_session()
        response = session.get("https://www.googleapis.com/oauth2/v2/userinfo", timeout=15)
        response.raise_for_status()
        return response.json()

    async def fetch_google_user_info(self, request_url: str, state: str) -> Dict[str, Any]:
        return await asyncio.to_thread(self._fetch_google_user_info_sync, request_url, state)

    async def create_or_update_google_user(self, user_info: Dict[str, Any]) -> User:
        email = str(user_info.get("email", "")).lower().strip()
        name = str(user_info.get("name") or user_info.get("given_name") or email.split("@")[0]).strip()
        profile_pic = user_info.get("picture")

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Google account did not return an email address",
            )

        user = await User.find_one(User.email == email)
        if user:
            if profile_pic and not user.profile_pic:
                user.profile_pic = profile_pic
            if name and not user.name:
                user.name = name
            await user.save()
            return user

        user = User(
            name=name,
            email=email,
            password=None,
            provider="google",
            profile_pic=profile_pic,
            created_at=datetime.utcnow(),
        )
        await user.save()
        return user

    # === Local users ===
    async def create_local_user(self, name: str, email: EmailStr, password: str) -> User:
        validate_password(password)
        normalized_email = str(email).lower().strip()
        existing_user = await User.find_one(User.email == normalized_email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            )

        user = User(
            name=name.strip(),
            email=normalized_email,
            password=self.hash_password(password),
            provider="local",
            profile_pic=None,
            password_changed_at=datetime.utcnow(),
            created_at=datetime.utcnow(),
        )
        await user.save()
        return user

    async def authenticate_local_user(self, email: EmailStr, password: str) -> User:
        normalized_email = str(email).lower().strip()
        user = await User.find_one(User.email == normalized_email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if user.provider == "google" and not user.password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="This account uses Google sign-in. Continue with Google.",
            )

        if not self.verify_password(password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        return user

    async def get_user_by_id(self, user_id: Optional[str]) -> User:
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )
        try:
            user = await User.get(user_id)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            ) from exc
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )
        return user

    # === Request helpers ===
    def get_token_from_request(self, request: Request) -> Optional[str]:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header.removeprefix("Bearer ").strip()
        return request.cookies.get(config.AUTH_COOKIE_NAME)

    def uses_bearer_token(self, request: Request) -> bool:
        return request.headers.get("Authorization", "").startswith("Bearer ")

    async def get_current_user(self, request: Request) -> User:
        cached_user = getattr(request.state, "current_user", None)
        if cached_user is not None:
            return cached_user

        token = self.get_token_from_request(request)
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        user = await self.user_from_access_token(token)
        request.state.current_user = user
        return user

    # === Password reset ===
    async def create_password_reset_token(
        self, user: User, requested_by_ip: Optional[str] = None
    ) -> str:
        now = utcnow().replace(tzinfo=None)
        previous = await PasswordResetToken.find(
            PasswordResetToken.user_id == str(user.id),
            PasswordResetToken.used_at == None,  # noqa: E711
        ).to_list()
        for token in previous:
            token.used_at = now
            await token.save()

        raw_token = generate_token(32)
        reset = PasswordResetToken(
            user_id=str(user.id),
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(minutes=config.PASSWORD_RESET_EXPIRE_MINUTES),
            requested_by_ip=requested_by_ip,
        )
        await reset.save()
        return raw_token

    async def reset_password(self, raw_token: str, new_password: str) -> User:
        validate_password(new_password)
        token = await PasswordResetToken.find_one(
            PasswordResetToken.token_hash == hash_token(raw_token or "")
        )
        if not token or token.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password reset link is invalid or has expired.",
            )
        expires_at = as_aware(token.expires_at)
        if expires_at is None or expires_at <= utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password reset link is invalid or has expired.",
            )

        user = await self.get_user_by_id(token.user_id)
        user.password = self.hash_password(new_password)
        user.password_changed_at = utcnow().replace(tzinfo=None)
        if user.provider == "google":
            user.provider = "local"
        await user.save()

        token.used_at = utcnow().replace(tzinfo=None)
        await token.save()
        await self.revoke_all_refresh_tokens(str(user.id))
        return user

    def serialize_user(self, user: User) -> Dict[str, Any]:
        return {
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "provider": user.provider,
            "profilePic": user.profile_pic,
            "createdAt": user.created_at,
        }
