"""Registro do fim da emergencia e do vencimento da concessao individual (SPEC-002, R5).

A validade e conferida na propria consulta (T11): esta passagem nao muda acesso nenhum,
so grava na auditoria, uma vez, o que venceu desde a ultima. Roda no laco da
`files-quarantine`. O usuario dos eventos e a propria rotina.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from files_api.application.folder_access import utc_now
from files_api.application.ports.access_audit_log import AccessAuditLog
from files_api.application.ports.folder_repository import FolderRepository
from files_api.domain.access_audit import (
    EXPIRATION_ROUTINE_ACTOR,
    AccessAuditAction,
    AccessAuditEvent,
)


@dataclass(frozen=True, slots=True)
class ExpirationReport:
    expired_grants: int
    ended_emergencies: int


class AccessExpirationAudit:
    def __init__(
        self,
        folders: FolderRepository,
        audit: AccessAuditLog,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._folders = folders
        self._audit = audit
        self._clock = clock

    def run(self) -> ExpirationReport:
        now = self._clock()
        grants = 0
        for grant in self._folders.pending_grant_expirations(now):
            # Marca antes de registrar: duas passagens ao mesmo tempo nao duplicam.
            if not self._folders.mark_grant_expiry_recorded(grant.grant_id, now):
                continue
            self._audit.record(
                AccessAuditEvent(
                    action=AccessAuditAction.INDIVIDUAL_GRANT_EXPIRED,
                    user_id=EXPIRATION_ROUTINE_ACTOR,
                    resource_type="accessGrant",
                    resource_id=grant.grant_id,
                    occurred_at=now,
                    folder_id=grant.folder_id,
                    file_id=grant.file_id,
                    details={
                        "grantedUserId": grant.user_id,
                        "expiresAt": grant.expires_at.isoformat() if grant.expires_at else None,
                    },
                )
            )
            grants += 1

        emergencies = 0
        for access in self._folders.pending_emergency_ends(now):
            if not self._folders.mark_emergency_end_recorded(access.emergency_id, now):
                continue
            self._audit.record(
                AccessAuditEvent(
                    action=AccessAuditAction.EMERGENCY_ENDED,
                    user_id=EXPIRATION_ROUTINE_ACTOR,
                    resource_type="emergencyAccess",
                    resource_id=access.emergency_id,
                    occurred_at=now,
                    folder_id=access.folder_id,
                    details={
                        "openedById": access.opened_by_id,
                        "endedAt": access.expires_at.isoformat(),
                    },
                )
            )
            emergencies += 1

        return ExpirationReport(expired_grants=grants, ended_emergencies=emergencies)
