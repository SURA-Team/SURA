"""Entradas e saidas da previa de link, em camelCase (ADR-010; SPEC-032, T059 e T060).

Formatos do Contrato OpenAPI de Chat: `LinkPreviewInput`, `LinkPreviewResult` e
`LinkPreview`. O endereco da imagem na origem nunca sai: so `hasImage`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import StringConstraints

from chat_api.api.validation import StrictModel
from chat_api.application.link_preview_service import LinkPreviewResultView
from chat_api.domain.link_preview import URL_MAX_LENGTH, AttachedLinkPreview

IMAGE_MEDIA_TYPE = "image/jpeg"
IMAGE_HEADERS = {
    "Cache-Control": "private, max-age=600",
    "X-Content-Type-Options": "nosniff",
}


class LinkPreviewInput(StrictModel):
    """`LinkPreviewInput`. Esquema e servidor sao conferidos no caso de uso (400 em `url`)."""

    url: Annotated[str, StringConstraints(min_length=1, max_length=URL_MAX_LENGTH)]


def present_link_preview(preview: AttachedLinkPreview) -> dict[str, Any]:
    """`LinkPreview`: os textos so quando preenchidos."""

    body: dict[str, Any] = {"id": preview.id, "url": preview.url}
    if preview.title is not None:
        body["title"] = preview.title
    if preview.description is not None:
        body["description"] = preview.description
    if preview.site_name is not None:
        body["siteName"] = preview.site_name
    body["hasImage"] = preview.has_image
    return body


def present_link_preview_result(view: LinkPreviewResultView) -> dict[str, Any]:
    """`LinkPreviewResult`: `preview` e `expiresAt` so na pronta."""

    body: dict[str, Any] = {"status": view.status.value, "url": view.url}
    if view.preview is not None:
        body["preview"] = present_link_preview(view.preview)
    if view.expires_at is not None:
        body["expiresAt"] = _datetime(view.expires_at)
    return body


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
