"""Quem pode continuar um envio: `completeFileUpload` e `renewFileUploadUrl` (SPEC-001)."""

from __future__ import annotations

from files_api.application.errors import PermissionDeniedError
from files_api.domain.file import FileRecord
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    Principal,
    create_permission_for,
)


def check_uploader(principal: Principal, record: FileRecord) -> None:
    """So quem criou o registro, com a permissao de `createFile` para a finalidade.

    Vale para `completeFileUpload` e `renewFileUploadUrl` (contrato de Arquivos,
    `UploadForbidden`; ADR-054, item 4).
    """

    required = create_permission_for(record.purpose)
    if not principal.has_unrestricted(required) or not record.sent_by(principal.user_id):
        raise PermissionDeniedError(required)


def check_can_upload(principal: Principal) -> None:
    """Recusa quem nao tem nenhuma permissao de envio, antes da busca do registro.

    Assim a resposta nao revela se o arquivo existe (como em `getFile`).
    """

    if not (
        principal.has_unrestricted(FILES_CREATE)
        or principal.has_unrestricted(FILES_CHAT_ATTACHMENTS_CREATE)
    ):
        raise PermissionDeniedError(FILES_CREATE)
