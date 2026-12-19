import asyncio

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import _configure_sentry, app
from app.utils.metrics import (
    CONTENT_TYPE_LATEST,
    increment,
    observe,
    observe_upstream,
    render_prometheus,
    reset_metrics,
)


@pytest.fixture(autouse=True)
def clean_metrics():
    reset_metrics()
    yield
    reset_metrics()


def test_increment_and_render_prometheus():
    increment("voxdocs_test_total", {"kind": "ok"})
    increment("voxdocs_test_total", {"kind": "ok"}, amount=2)
    observe("voxdocs_test_duration_seconds", {"kind": "ok"}, 0.02)
    observe("voxdocs_test_duration_seconds", {"kind": "ok"}, 0.08)

    body = render_prometheus()

    assert "# TYPE voxdocs_test_total counter" in body
    assert 'voxdocs_test_total{kind="ok"} 3' in body
    assert "# TYPE voxdocs_test_duration_seconds histogram" in body
    assert 'voxdocs_test_duration_seconds_bucket{kind="ok",le="0.1"} 2' in body
    assert 'voxdocs_test_duration_seconds_bucket{kind="ok",le="+Inf"} 2' in body
    assert 'voxdocs_test_duration_seconds_count{kind="ok"} 2' in body


def test_observe_upstream_records_duration_and_failure():
    async def failing_call():
        async with observe_upstream("groq", "chat_completions"):
            await asyncio.sleep(0)
            raise RuntimeError("upstream down")

    with pytest.raises(RuntimeError, match="upstream down"):
        asyncio.run(failing_call())

    body = render_prometheus()
    assert 'voxdocs_upstream_failures_total{operation="chat_completions",service="groq"} 1' in body
    assert "# TYPE voxdocs_upstream_duration_seconds histogram" in body


def test_metrics_endpoint_returns_prometheus_content_type():
    response = TestClient(app).get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"] == CONTENT_TYPE_LATEST
    assert "voxdocs_" in response.text or response.text == "\n"


def test_configure_sentry_is_noop_without_dsn(monkeypatch):
    monkeypatch.setattr(config, "SENTRY_DSN", "")

    assert _configure_sentry() is None
