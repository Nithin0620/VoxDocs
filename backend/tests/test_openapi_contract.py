import json
from pathlib import Path

from app.main import app

SNAPSHOT = Path(__file__).parent / "fixtures" / "openapi_snapshot.json"


def test_openapi_schema_matches_snapshot():
    schema = app.openapi()
    assert schema == json.loads(SNAPSHOT.read_text())


def test_openapi_exposes_required_contract():
    schema = app.openapi()
    paths = schema["paths"]

    expected = {
        "/api/v1/auth/signup",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/upload/",
        "/api/v1/upload/status",
        "/api/v1/ask/",
        "/api/v1/ask/session",
        "/api/v1/documents",
        "/api/v1/documents/{doc_id}/file",
        "/api/v1/documents/{doc_id}/reindex",
        "/api/v1/session/new",
        "/api/v1/voice/speech-to-text",
        "/api/v1/voice/text-to-speech",
    }
    assert expected.issubset(paths)

    answer = schema["components"]["schemas"]["AnswerResponse"]["properties"]
    assert {"answer", "sources", "audio_url", "confidence"}.issubset(answer)
    signup = schema["components"]["schemas"]["SignupRequest"]["properties"]
    assert {"name", "email", "password"}.issubset(signup)
