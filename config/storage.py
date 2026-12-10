"""Backend de stockage média Cloudinary natif pour Django 5.2 (STORAGES)."""

from __future__ import annotations

import os
from pathlib import PurePosixPath
from typing import IO

import cloudinary
import cloudinary.api
import cloudinary.uploader
import cloudinary.utils
from django.conf import settings
from django.core.files.base import File
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


def is_cloudinary_configured() -> bool:
    """True si CLOUDINARY_URL ou le triplet cloud_name/api_key/api_secret est présent."""
    if os.environ.get("CLOUDINARY_URL", "").strip():
        return True
    cfg = cloudinary.config()
    return bool(
        (getattr(cfg, "cloud_name", None) or "").strip()
        and (getattr(cfg, "api_key", None) or "").strip()
        and (getattr(cfg, "api_secret", None) or "").strip()
    )


@deconstructible
class CloudinaryMediaStorage(Storage):
    """Stockage média Django déléguant les fichiers vers Cloudinary (HTTPS forcé)."""

    def __init__(self, folder: str | None = None) -> None:
        self.folder = (folder or getattr(settings, "CLOUDINARY_FOLDER", "tchadelan")).strip("/")

    def _public_id(self, name: str) -> str:
        clean_name = name.replace("\\", "/").lstrip("/")
        if self.folder and not clean_name.startswith(f"{self.folder}/"):
            clean_name = f"{self.folder}/{clean_name}"
        stem = str(PurePosixPath(clean_name).with_suffix(""))
        return stem

    def _save(self, name: str, content: IO[bytes] | File) -> str:
        if hasattr(content, "seek"):
            content.seek(0)
        public_id = self._public_id(name)
        result = cloudinary.uploader.upload(
            content,
            public_id=public_id,
            resource_type="auto",
            overwrite=True,
            unique_filename=False,
        )
        return str(result.get("public_id") or public_id)

    def url(self, name: str | None) -> str:
        if not name:
            return ""
        url_str, _ = cloudinary.utils.cloudinary_url(
            self._public_id(name),
            resource_type="auto",
            secure=True,
        )
        return url_str

    def exists(self, name: str) -> bool:
        try:
            cloudinary.api.resource(self._public_id(name))
            return True
        except Exception:
            return False

    def delete(self, name: str) -> None:
        if not name:
            return
        cloudinary.uploader.destroy(self._public_id(name), invalidate=True)
