"""Conversao dos registros de arquivo para os formatos do contrato."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from files_api.application.file_read_url_service import FileReadUrl
from files_api.application.file_service import FileUploadView
from files_api.application.file_uploader_options import FileUploader
from files_api.application.pagination import PagedResult
from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.application.uploader_names import FileView
from files_api.domain.file import FilePurpose, FileRecord
from files_api.domain.upload_policy import TypeLimit, UploadPolicy


def present_file(record: FileRecord, uploaded_by_name: str | None = None) -> dict[str, Any]:
    """Monta o objeto `File` do contrato.

    `name` fica ausente quando nao informado, e `uploadedByName`, quando o Servico de
    Usuarios nao o informa.
    """

    file: dict[str, Any] = {
        "id": record.file_id,
        "contentType": record.content_type.value,
        "purpose": record.purpose.value,
        "status": record.status.value,
        "uploadedById": record.uploaded_by_id,
        "uploadedAt": format_utc(record.uploaded_at),
        "sizeBytes": record.size_bytes,
    }
    if record.name is not None:
        file["name"] = record.name
    # SPEC-002: so o arquivo de pasta traz a pasta e o modo de acesso.
    if record.folder_id is not None:
        file["folderId"] = record.folder_id
        file["accessMode"] = record.access_mode.value
    if uploaded_by_name is not None:
        file["uploadedByName"] = uploaded_by_name

    return file


def present_file_summary(record: FileRecord) -> dict[str, Any]:
    """Monta o resumo de `getFileSummary`, sem conteudo nem URL (SPEC-029, R10).

    `name` fica ausente quando nao informado.
    """

    summary: dict[str, Any] = {
        "id": record.file_id,
        "purpose": record.purpose.value,
        "contentType": record.content_type.value,
        "sizeBytes": record.size_bytes,
        "status": record.status.value,
        "uploadedById": record.uploaded_by_id,
    }
    if record.name is not None:
        summary["name"] = record.name

    return summary


def present_file_view(view: FileView) -> dict[str, Any]:
    """Monta o objeto `File` com o nome de quem enviou (`getFile` e `searchFiles`)."""

    return present_file(view.record, view.uploaded_by_name)


def present_file_page(result: PagedResult[FileView]) -> dict[str, Any]:
    """Monta a pagina do `searchFiles`: os itens `File` e a paginacao do contrato."""

    return {
        "items": [present_file_view(view) for view in result.items],
        "pagination": _present_pagination(result),
    }


def present_uploader_page(result: PagedResult[FileUploader]) -> dict[str, Any]:
    """Monta a pagina do `getFileUploaderOptions`; sem nome, o item vem so com `id`."""

    items = []
    for uploader in result.items:
        item = {"id": uploader.user_id}
        if uploader.name is not None:
            item["name"] = uploader.name
        items.append(item)

    return {"items": items, "pagination": _present_pagination(result)}


def _present_pagination(result: PagedResult[Any]) -> dict[str, int]:
    return {
        "page": result.page,
        "pageSize": result.page_size,
        "totalItems": result.total_items,
        "totalPages": result.total_pages,
    }


def present_file_upload(view: FileUploadView) -> dict[str, Any]:
    """Monta o objeto `FileUpload` do contrato."""

    return {
        "fileId": view.record.file_id,
        "status": view.record.status.value,
        "uploadUrl": view.upload_url.url,
        "uploadUrlExpiresAt": format_utc(view.upload_url.expires_at),
    }


def present_upload_policy(policy: UploadPolicy) -> dict[str, Any]:
    """Monta o objeto `FileUploadPolicy`: toda finalidade aparece uma vez."""

    return {
        "purposes": [
            {
                "purpose": purpose.value,
                "types": [_present_type_limit(limit) for limit in policy.types_for(purpose)],
            }
            for purpose in FilePurpose
        ]
    }


def _present_type_limit(limit: TypeLimit) -> dict[str, Any]:
    item: dict[str, Any] = {
        "contentType": limit.content_type.value,
        "maxSizeBytes": limit.max_size_bytes,
    }
    if limit.max_duration_seconds is not None:
        item["maxDurationSeconds"] = limit.max_duration_seconds
    return item


def present_read_url(signed: SignedUrl) -> dict[str, Any]:
    """Monta o objeto `ReadUrl` do contrato."""

    return {
        "url": signed.url,
        "expiresAt": format_utc(signed.expires_at),
    }


def present_read_urls(items: list[FileReadUrl]) -> dict[str, Any]:
    """Monta a resposta do `getFileReadUrls`: um `FileReadUrlItem` por arquivo servido."""

    return {"items": [{"fileId": item.file_id, **present_read_url(item.signed)} for item in items]}


def format_utc(value: datetime) -> str:
    """Data e hora em ISO 8601 UTC, com `Z` e sem fracao de segundo."""

    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
