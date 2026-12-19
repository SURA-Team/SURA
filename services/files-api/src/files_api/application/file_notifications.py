"""Avisos do Servico de Arquivos: a verificacao do arquivo (SPEC-040, D17 e D18) e o
acesso de emergencia (SPEC-002, D4).

O pedido de envio e gravado na transacao de `FileRepository.transition`, quando o
arquivo sai da quarentena: liberado pela varredura, ou removido por recusa, por prazo
vencido ou por conteudo invalido. Os tres caminhos passam por la.

- Biblioteca (`general`): `files.fileReleased` ou `files.fileRejected`, para quem
  enviou, sem autor (quem decide e a verificacao). O grupo e o envio (`uploadBatchId`);
  sem ele, cada arquivo e um grupo.
- Foto de perfil recusada **ja vinculada** (`userProfile`, depois da conclusao do
  autocadastro): `profile.photoRejected`. A foto recusada durante o preenchimento, sem
  vinculo, e a foto liberada nao geram aviso (D18).
- Foto da propriedade, anexo do Chat, exclusao e limpeza de orfaos nao geram aviso.

O motivo da recusa nunca vai no evento (SPEC-001, FR-012, e `DEC-065` q2).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from zoneinfo import ZoneInfo

from sura_common.notifications import NotificationEvent, NotificationRecipient

from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.file import FilePurpose, FileRecord, FileStatus

FILE_RELEASED = "files.fileReleased"
FILE_REJECTED = "files.fileRejected"
PHOTO_REJECTED = "profile.photoRejected"
EMERGENCY_ACCESS_OPENED = "files.emergencyAccessOpened"
# Limite de cada valor de `params` no contrato de Notificacoes.
MAX_PARAM_LENGTH = 300

_RELEASED_SUFFIX = "released"
_REJECTED_SUFFIX = "rejected"


def event_key(file_id: str, status: FileStatus) -> str:
    """Chave do evento: o arquivo e o resultado, igual em toda repeticao (D17)."""

    suffix = _RELEASED_SUFFIX if status is FileStatus.RELEASED else _REJECTED_SUFFIX
    return f"{file_id}:{suffix}"


def event_keys_for(record: FileRecord) -> list[str]:
    """Chaves dos pedidos que a mudanca para a situacao do registro pode ter gravado."""

    if record.status in (FileStatus.RELEASED, FileStatus.REMOVED):
        return [event_key(record.file_id, record.status)]
    return []


def notification_events(
    previous: FileRecord,
    updated: FileRecord,
    profile_photo_linked: Callable[[], bool],
) -> list[NotificationEvent]:
    """Eventos da mudanca de `previous` para `updated`, na mesma transacao.

    `profile_photo_linked` consulta o vinculo `userProfile` com o registro bloqueado; so
    e chamada para a foto de perfil recusada.
    """

    if previous.status is not FileStatus.QUARANTINED:
        return []
    if updated.status not in (FileStatus.RELEASED, FileStatus.REMOVED):
        return []

    if updated.purpose is FilePurpose.GENERAL:
        return _library_events(updated)
    if (
        updated.purpose is FilePurpose.PROFILE_PHOTO
        and updated.status is FileStatus.REMOVED
        and profile_photo_linked()
    ):
        return [
            NotificationEvent(
                event_key=event_key(updated.file_id, updated.status),
                type=PHOTO_REJECTED,
                occurred_at=updated.updated_at,
                recipients=(NotificationRecipient(updated.uploaded_by_id),),
                item_id=updated.file_id,
            )
        ]
    return []


def emergency_event_key(emergency_id: str) -> str:
    return f"{emergency_id}:opened"


def emergency_events(
    emergency: EmergencyAccess,
    folder_name: str,
    manager_ids: Iterable[str],
    time_zone: str,
) -> list[NotificationEvent]:
    """Aviso aos responsaveis da unidade dona (FR-018); sem responsavel, nao ha aviso.

    Os horarios vao prontos, no fuso do SURA. O motivo nao vai no evento: fica no detalhe,
    que o aplicativo consulta com o acesso de quem le (ARQ 02.44).
    """

    recipients = tuple(NotificationRecipient(user_id) for user_id in dict.fromkeys(manager_ids))
    if not recipients:
        return []
    zone = ZoneInfo(time_zone)
    return [
        NotificationEvent(
            event_key=emergency_event_key(emergency.emergency_id),
            type=EMERGENCY_ACCESS_OPENED,
            occurred_at=emergency.opened_at,
            recipients=recipients,
            item_id=emergency.emergency_id,
            params={
                "folderId": emergency.folder_id,
                "folderName": folder_name[:MAX_PARAM_LENGTH],
                "openedTime": emergency.opened_at.astimezone(zone).strftime("%H:%M"),
                "expiresTime": emergency.expires_at.astimezone(zone).strftime("%H:%M"),
            },
        )
    ]


def _library_events(record: FileRecord) -> list[NotificationEvent]:
    if not record.name:
        # O nome e obrigatorio na biblioteca desde a SPEC-001, e o texto do aviso o usa.
        return []
    released = record.status is FileStatus.RELEASED
    return [
        NotificationEvent(
            event_key=event_key(record.file_id, record.status),
            type=FILE_RELEASED if released else FILE_REJECTED,
            occurred_at=record.updated_at,
            recipients=(NotificationRecipient(record.uploaded_by_id),),
            item_id=record.file_id,
            group_key=record.upload_batch_id,
            params={"fileName": record.name[:MAX_PARAM_LENGTH]},
        )
    ]
