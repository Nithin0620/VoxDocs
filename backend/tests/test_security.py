from datetime import timedelta

import httpx
import pytest
from beanie import init_beanie
from fastapi import FastAPI, HTTPException
from mongomock_motor import AsyncMongoMockClient

from app import config
from app.db.models import (
    Document,
    Message,
    PasswordResetToken,
    RefreshToken,
    RevokedToken,
    Session,
    Usage,
    User,
)
from app.middleware.security import CSRFMiddleware, SecurityHeadersMiddleware
from app.services.auth_service import AuthService
from app.services.usage_service import UsageService
from app.utils.files import looks_like_audio, looks_like_pdf
from app.utils.rate_limit import SlidingWindowLimiter
from app.utils.security import hash_token, utcnow, validate_password


@pytest.fixture
async def auth():
    client = AsyncMongoMockClient()
    await init_beanie(
        database=client.get_database("voxdocs_security_test"),
        document_models=[
            User,
            Session,
            Message,
            Document,
            RefreshToken,
            RevokedToken,
            PasswordResetToken,
            Usage,
        ],
    )
    yield AuthService()
    client.close()


async def _user(email: str = "alice@example.com", password: str = "password123") -> User:
    service = AuthService()
    return await service.create_local_user("Alice", email, password)


def test_password_policy():
    with pytest.raises(HTTPException) as exc:
        validate_password("short")
    assert exc.value.status_code == 400
    assert validate_password("a" * config.PASSWORD_MIN_LENGTH)


def test_magic_byte_sniffing():
    assert looks_like_pdf(b"%PDF-1.7\n...")
    assert not looks_like_pdf(b"<html>not a pdf</html>")
    assert looks_like_audio(b"ID3\x04\x00")
    assert looks_like_audio(b"RIFF\x00\x00\x00\x00WAVEfmt ")
    assert not looks_like_audio(b"%PDF-1.7")


async def test_access_token_revocation(auth):
    user = await _user()
    token = auth.create_access_token(str(user.id), user.email, user.provider)
    assert (await auth.user_from_access_token(token)).id == user.id

    await auth.revoke_access_token(token)
    with pytest.raises(HTTPException) as exc:
        await auth.user_from_access_token(token)
    assert exc.value.status_code == 401


async def test_password_change_invalidates_access_token(auth):
    user = await _user()
    token = auth.create_access_token(str(user.id), user.email, user.provider)

    user.password_changed_at = utcnow().replace(tzinfo=None) + timedelta(minutes=1)
    await user.save()

    with pytest.raises(HTTPException):
        await auth.user_from_access_token(token)


async def test_refresh_rotation_and_reuse_detection(auth):
    user = await _user()
    first = await auth.create_refresh_token(user)
    assert (await auth.rotate_refresh_token(first))[0].id == user.id

    with pytest.raises(HTTPException):
        await auth.rotate_refresh_token(first)

    second = await auth.create_refresh_token(user)
    assert (await auth.user_from_refresh_cookie(second)).id == user.id


async def test_password_reset_is_single_use(auth):
    user = await _user()
    refresh = await auth.create_refresh_token(user)
    raw = await auth.create_password_reset_token(user)

    await auth.reset_password(raw, "new-password-123")
    assert await auth.user_from_refresh_cookie(refresh) is None

    with pytest.raises(HTTPException):
        await auth.reset_password(raw, "another-password-123")

    user = await User.get(user.id)
    assert auth.verify_password("new-password-123", user.password)
    assert await PasswordResetToken.find(
        PasswordResetToken.token_hash == hash_token(raw)
    ).count() == 1


async def test_usage_caps_and_daily_reset():
    client = AsyncMongoMockClient()
    await init_beanie(
        database=client.get_database("voxdocs_usage_test"),
        document_models=[Usage, Document],
    )
    usage_service = UsageService()

    await usage_service.enforce("u1", chat=config.DAILY_CHAT_REQUESTS)
    with pytest.raises(HTTPException) as exc:
        await usage_service.enforce("u1", chat=1)
    assert exc.value.status_code == 429

    await usage_service.enforce("u1", uploads=config.DAILY_UPLOADS)
    await Document(
        user_id="u1", filename="big.pdf", file_path="/tmp/big.pdf", file_size=config.MAX_STORAGE_BYTES
    ).insert()
    with pytest.raises(HTTPException):
        await usage_service.enforce_storage("u1", 1)

    record = await usage_service.get_usage("u1")
    record.day = "1999-01-01"
    await record.save()
    reset = await usage_service.get_usage("u1")
    assert reset.chat_requests == 0 and reset.uploads == 0
    client.close()


def test_sliding_window_limiter():
    limiter = SlidingWindowLimiter()
    for _ in range(3):
        assert limiter.check("k", 3, 60)[0]
    allowed, retry_after = limiter.check("k", 3, 60)
    assert not allowed and retry_after >= 1
    limiter.reset("k")
    assert limiter.check("k", 3, 60)[0]


async def test_security_headers_and_csrf_middleware():
    app = FastAPI()
    app.add_middleware(CSRFMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    @app.post("/api/v1/action")
    async def action():
        return {"ok": True}

    @app.get("/health")
    async def health():
        return {"ok": True}

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"

        blocked = await client.post("/api/v1/action", headers={"Origin": "https://evil.example"})
        assert blocked.status_code == 403

        response = await client.post("/api/v1/action", headers={"Origin": config.FRONTEND_URL})
        assert response.status_code == 200


async def test_auth_http_flow_with_refresh_and_logout():
    from app.main import app

    client_db = AsyncMongoMockClient()
    await init_beanie(
        database=client_db.get_database("voxdocs_http_test"),
        document_models=[
            User,
            Session,
            Message,
            Document,
            RefreshToken,
            RevokedToken,
            PasswordResetToken,
            Usage,
        ],
    )

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        signup = await client.post(
            "/api/v1/auth/signup",
            json={"name": "Alice", "email": "http-alice@example.com", "password": "password123"},
        )
        assert signup.status_code == 200, signup.text
        assert config.AUTH_COOKIE_NAME in client.cookies
        assert config.AUTH_REFRESH_COOKIE_NAME in client.cookies

        me = await client.get("/api/v1/auth/me")
        assert me.status_code == 200 and me.json()["user"]["email"] == "http-alice@example.com"

        # Simulate an expired access cookie: the refresh cookie renews it.
        client.cookies.delete(config.AUTH_COOKIE_NAME)
        refreshed = await client.get("/api/v1/auth/me")
        assert refreshed.status_code == 200
        assert config.AUTH_COOKIE_NAME in client.cookies

        logout = await client.post("/api/v1/auth/logout")
        assert logout.status_code == 200
        assert config.AUTH_COOKIE_NAME not in client.cookies
        assert config.AUTH_REFRESH_COOKIE_NAME not in client.cookies

        after = await client.get("/api/v1/auth/me")
        assert after.status_code == 401
    client_db.close()
