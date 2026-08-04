import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.api.app.api.routes_jobs import list_jobs
from services.api.app.core.config import Settings, settings
from services.api.app.main import health_check


def test_job_listing_disabled_by_default(monkeypatch):
    monkeypatch.setattr(settings, "expose_job_listing", False, raising=False)

    with pytest.raises(HTTPException) as exc_info:
        list_jobs()

    assert exc_info.value.status_code == 404


def test_job_listing_has_explicit_development_override(monkeypatch):
    monkeypatch.setattr(settings, "expose_job_listing", True, raising=False)

    response = list_jobs()

    assert "jobs" in response


def test_health_exposes_configured_commit(monkeypatch):
    monkeypatch.setattr(settings, "app_commit_sha", "abc123", raising=False)

    assert health_check()["commit"] == "abc123"


def test_settings_read_public_api_environment(monkeypatch):
    monkeypatch.setenv("EXPOSE_JOB_LISTING", "true")
    monkeypatch.setenv("APP_COMMIT_SHA", "release456")

    configured = Settings()

    assert configured.expose_job_listing is True
    assert configured.app_commit_sha == "release456"
