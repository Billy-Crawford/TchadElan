"""Tests de configuration de déploiement production (Render, NeonDB, WhiteNoise, Cloudinary)."""

from __future__ import annotations

import importlib
from io import BytesIO

import pytest
from django.conf import settings
from django.core.files.base import ContentFile
from rest_framework.test import APIClient

from config.storage import CloudinaryMediaStorage


def test_cloudinary_media_storage_upload_url_and_delete(monkeypatch) -> None:
    uploaded_calls: list[dict[str, object]] = []
    destroyed_calls: list[tuple[str, bool]] = []

    def _fake_upload(content, **kwargs):
        uploaded_calls.append({"size": len(content.read()), **kwargs})
        return {"public_id": kwargs["public_id"]}

    def _fake_url(public_id, **kwargs):
        assert kwargs.get("secure") is True
        return (f"https://res.cloudinary.com/demo/image/upload/{public_id}", {})

    def _fake_destroy(public_id, **kwargs):
        destroyed_calls.append((public_id, bool(kwargs.get("invalidate"))))
        return {"result": "ok"}

    monkeypatch.setattr("cloudinary.uploader.upload", _fake_upload)
    monkeypatch.setattr("cloudinary.utils.cloudinary_url", _fake_url)
    monkeypatch.setattr("cloudinary.uploader.destroy", _fake_destroy)

    storage = CloudinaryMediaStorage(folder="tchadelan")
    saved_name = storage._save("schools/logo.png", ContentFile(b"fake-png-bytes"))

    assert saved_name == "tchadelan/schools/logo"
    assert uploaded_calls[0]["resource_type"] == "auto"
    assert uploaded_calls[0]["size"] == len(b"fake-png-bytes")
    assert (
        storage.url("schools/logo.png")
        == "https://res.cloudinary.com/demo/image/upload/tchadelan/schools/logo"
    )

    storage.delete("schools/logo.png")
    assert destroyed_calls == [("tchadelan/schools/logo", True)]

    buf_name = storage._save("docs/guide.pdf", BytesIO(b"%PDF-1.4"))
    assert buf_name == "tchadelan/docs/guide"


def test_base_middleware_and_neondb_health_checks() -> None:
    import config.settings.base as base_settings

    sec_idx = settings.MIDDLEWARE.index("django.middleware.security.SecurityMiddleware")
    wn_idx = settings.MIDDLEWARE.index("whitenoise.middleware.WhiteNoiseMiddleware")
    assert wn_idx == sec_idx + 1
    assert base_settings.DATABASES["default"]["CONN_HEALTH_CHECKS"] is True
    assert base_settings.DATABASES["default"]["CONN_MAX_AGE"] == 0
    assert "cloudinary" in settings.INSTALLED_APPS
    assert settings.STORAGES["staticfiles"]["BACKEND"] == (
        "whitenoise.storage.CompressedStaticFilesStorage"
    )


def test_prod_settings_render_proxy_and_hostname(monkeypatch) -> None:
    monkeypatch.setenv("DJANGO_SECRET_KEY", "prod-test-secret-key-at-least-32-chars")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "tchadelan-api.onrender.com")
    monkeypatch.setenv("EMAIL_HOST_USER", "brevo-user@example.td")

    import config.settings.prod as prod_settings

    reloaded = importlib.reload(prod_settings)
    assert reloaded.DEBUG is False
    assert reloaded.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
    assert "tchadelan-api.onrender.com" in reloaded.ALLOWED_HOSTS
    assert "https://tchadelan-api.onrender.com" in reloaded.CSRF_TRUSTED_ORIGINS
    assert reloaded.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"


@pytest.mark.django_db
def test_health_endpoint_ok() -> None:
    client = APIClient()
    resp = client.get("/api/health/")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok", "version": "1.0.0"}
