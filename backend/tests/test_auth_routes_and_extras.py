from datetime import datetime
from types import SimpleNamespace

import pytest
from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.responses import Response

from app import config
from app.models.auth_models import (
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
)
from app.routes import auth
from app.services.email_service import EmailService
from app.utils.embeddings import EmbeddingGenerator
from app.utils.errors import UpstreamServiceError


def make_user():
    return SimpleNamespace(
        id="u1",
        name="Test",
        email="test@example.com",
        provider="local",
        profile_pic=None,
        created_at=datetime.utcnow(),
    )


def make_request(path="/", query="", cookies=None):
    headers = []
    if cookies:
        headers.append((b"cookie", cookies.encode()))
    scope = {
        "type": "http",
        "method": "GET",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": headers,
        "client": ("127.0.0.1", 1234),
        "scheme": "http",
        "server": ("testserver", 80),
    }
    return Request(scope)


class FakeAuthService:
    def __init__(self, *, user=None, error=None):
        self.user = user or make_user()
        self.error = error
        self.started = []
        self.revoked_access = []
        self.revoked_refresh = []
        self.cleared = []
        self.reset = []

    async def create_local_user(self, name, email, password):
        if self.error:
            raise self.error
        return self.user

    async def authenticate_local_user(self, email, password):
        return self.user

    async def refresh_session(self, response, request):
        return self.user

    async def start_session(self, response, user, request):
        self.started.append(user)
        return "token"

    def get_google_authorization_url(self):
        return "https://accounts.example/oauth", "state-123"

    async def fetch_google_user_info(self, url, state):
        return {"email": "g@example.com"}

    async def create_or_update_google_user(self, info):
        return self.user

    def get_token_from_request(self, request):
        return "access"

    async def revoke_access_token(self, token):
        self.revoked_access.append(token)

    async def revoke_refresh_token(self, cookie):
        self.revoked_refresh.append(cookie)

    def clear_auth_cookies(self, response):
        self.cleared.append(response)

    async def reset_password(self, token, password):
        if self.error:
            raise self.error
        self.reset.append((token, password))


@pytest.mark.asyncio
async def test_signup_login_refresh_and_me():
    service = FakeAuthService()
    response = Response()
    request = make_request()

    signup = await auth.signup(
        SignupRequest(name="Test", email="test@example.com", password="Password123!"),
        request,
        response,
        service,
    )
    assert signup.success is True
    login = await auth.login(
        LoginRequest(email="test@example.com", password="Password123!"),
        request,
        response,
        service,
    )
    assert login.user.email == "test@example.com"
    refreshed = await auth.refresh(request, response, service)
    assert refreshed.message == "Session refreshed"
    me = await auth.me(request, service.user)
    assert me.user.id == "u1"
    assert service.started


@pytest.mark.asyncio
async def test_google_login_and_callback_paths():
    service = FakeAuthService()
    login = await auth.google_login(service)
    assert login.status_code == 302
    assert any(
        cookie.startswith(f"{config.GOOGLE_OAUTH_STATE_COOKIE}=")
        for cookie in login.headers.getlist("set-cookie")
    )

    error = await auth.google_callback(make_request(query="error=denied"), service)
    assert "error=denied" in error.headers["location"]

    missing = await auth.google_callback(make_request(), service)
    assert "could%20not%20be%20verified" in missing.headers["location"]

    matched = await auth.google_callback(
        make_request(
            query="state=state-123",
            cookies=f"{config.GOOGLE_OAUTH_STATE_COOKIE}=state-123",
        ),
        service,
    )
    assert "status=success" in matched.headers["location"]
    assert service.started


@pytest.mark.asyncio
async def test_logout_and_reset_password():
    service = FakeAuthService()
    response = Response()
    request = make_request(cookies=f"{config.AUTH_REFRESH_COOKIE_NAME}=refresh")

    logged_out = await auth.logout(request, response, service)
    assert logged_out.success is True
    assert service.revoked_access == ["access"]
    assert service.revoked_refresh == ["refresh"]
    assert service.cleared

    reset = await auth.reset_password(
        ResetPasswordRequest(token="token-1234567890", new_password="Password123!"),
        response,
        service,
    )
    assert reset.success is True
    assert service.reset == [("token-1234567890", "Password123!")]


@pytest.mark.asyncio
async def test_email_service_without_key_and_success(monkeypatch):
    monkeypatch.setattr(config, "APP_ENV", "test")
    assert await EmailService(api_key="", sender="a@example.com").send_password_reset(
        "b@example.com", "http://reset"
    ) is False

    class FakeResponse:
        status_code = 200

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, *args, **kwargs):
            assert kwargs["json"]["to"] == ["b@example.com"]
            return FakeResponse()

    monkeypatch.setattr("app.services.email_service.httpx.AsyncClient", FakeClient)
    assert await EmailService(api_key="key", sender="a@example.com").send_password_reset(
        "b@example.com", "http://reset"
    ) is True


@pytest.mark.asyncio
async def test_email_service_rejection_and_network_error(monkeypatch):
    class FakeResponse:
        status_code = 500

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("app.services.email_service.httpx.AsyncClient", FakeClient)
    service = EmailService(api_key="key", sender="a@example.com")
    assert await service.send_password_reset("b@example.com", "http://reset") is False

    import httpx

    class BrokenClient(FakeClient):
        async def post(self, *args, **kwargs):
            raise httpx.HTTPError("down")

    monkeypatch.setattr("app.services.email_service.httpx.AsyncClient", BrokenClient)
    assert await service.send_password_reset("b@example.com", "http://reset") is False


@pytest.mark.asyncio
async def test_embedding_single_batch_and_empty():
    generator = EmbeddingGenerator(api_key="test", model="unknown-model")
    generator.embedding_dim = 0

    class Embeddings:
        def __init__(self):
            self.calls = []

        async def create(self, input, model):
            self.calls.append((input, model))
            if input == ["empty"]:
                return SimpleNamespace(data=[])
            return SimpleNamespace(
                data=[SimpleNamespace(embedding=[0.1, 0.2]) for _ in input]
            )

    embeddings = Embeddings()
    generator._client = SimpleNamespace(embeddings=embeddings, close=_noop)

    assert await generator.generate_embedding("hello") == [0.1, 0.2]
    assert generator.embedding_dim == 2
    assert await generator.generate_embeddings_batch(["a", "b"], batch_size=1) == [
        [0.1, 0.2],
        [0.1, 0.2],
    ]
    with pytest.raises(UpstreamServiceError):
        await generator.generate_embeddings_batch(["empty"])
    await generator.close()
    assert generator._client is None


async def _noop():
    return None


@pytest.mark.asyncio
async def test_forgot_password_uses_mocked_resend(monkeypatch):
    user = make_user()

    async def _find_one(*args, **kwargs):
        return user

    sent = []

    class FakeEmailService:
        async def send_password_reset(self, to_email, reset_url):
            sent.append((to_email, reset_url))
            return True

    class FakeUser:
        email = "email"

        find_one = staticmethod(_find_one)

    monkeypatch.setattr(auth, "User", FakeUser)
    monkeypatch.setattr(auth, "EmailService", FakeEmailService)

    service = FakeAuthService()

    async def create_token(target, requested_by_ip=None):
        sent.append(("ip", requested_by_ip))
        return "reset-token"

    service.create_password_reset_token = create_token
    response = await auth.forgot_password(
        ForgotPasswordRequest(email="TEST@EXAMPLE.COM"), make_request(), service
    )

    assert response.success is True
    assert "If an account exists" in response.message
    assert sent[0] == ("ip", "127.0.0.1")
    assert sent[1][0] == user.email
    assert sent[1][1].endswith("token=reset-token")
