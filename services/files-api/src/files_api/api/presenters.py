"""Conversao dos registros de arquivo para os formatos do contrato."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from files_api.application.file_service import FileUploadView
from files_api.application.ports.upload_url_signer import SignedUrl


def present_file_upload(view: FileUploadView) -> dict[str, Any]:
    """Monta o objeto `FileUpload` do contrato."""

    return {
        "fileId": view.record.file_id,
        "status": view.record.status.value,
        "uploadUrl": view.upload_url.url,
        "uploadUrlExpiresAt": format_utc(view.upload_url.expires_at),
    }


def present_read_url(signed: SignedUrl) -> dict[str, Any]:
    """Monta o objeto `ReadUrl` do contrato."""

    return {
        "url": signed.url,
        "expiresAt": format_utc(signed.expires_at),
    }


def format_utc(value: datetime) -> str:
    """Data e hora em ISO 8601 UTC, com `Z` e sem fracao de segundo."""

    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
