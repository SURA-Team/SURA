"""Eventos de auditoria do acesso as pastas (ADR-008; ADR-054, item 10).

Cada acao tem uma categoria fixa, conforme a tabela "Auditoria e historico" do plano da
SPEC-002: a concessao individual e a emergencia vao para "Acesso excepcional a
arquivos"; o resto, para "Alteracoes de cadastro", junto com o historico funcional.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

# Usuario dos eventos gravados pela rotina que registra o fim e o vencimento (R5).
EXPIRATION_ROUTINE_ACTOR = "files-api:record_access_expirations"


class AccessAuditCategory(str, Enum):
    REGISTRATION_CHANGES = "registration_changes"
    EXCEPTIONAL_FILE_ACCESS = "exceptional_file_access"


class AccessAuditAction(str, Enum):
    FOLDER_CREATED = "folder_created"
    FOLDER_RENAMED = "folder_renamed"
    FOLDER_DELETED = "folder_deleted"
    GRANT_CREATED = "access_grant_created"
    GRANT_REVOKED = "access_grant_revoked"
    FILE_ACCESS_MODE_CHANGED = "file_access_mode_changed"
    INDIVIDUAL_GRANT_CREATED = "individual_access_granted"
    INDIVIDUAL_GRANT_REVOKED = "individual_access_revoked"
    INDIVIDUAL_GRANT_EXPIRED = "individual_access_expired"
    EMERGENCY_OPENED = "emergency_access_opened"
    EMERGENCY_ENDED = "emergency_access_ended"
    EMERGENCY_FILE_ACCESSED = "emergency_file_accessed"


_EXCEPTIONAL = frozenset(
    {
        AccessAuditAction.INDIVIDUAL_GRANT_CREATED,
        AccessAuditAction.INDIVIDUAL_GRANT_REVOKED,
        AccessAuditAction.INDIVIDUAL_GRANT_EXPIRED,
        AccessAuditAction.EMERGENCY_OPENED,
        AccessAuditAction.EMERGENCY_ENDED,
        AccessAuditAction.EMERGENCY_FILE_ACCESSED,
    }
)


def category_of(action: AccessAuditAction) -> AccessAuditCategory:
    if action in _EXCEPTIONAL:
        return AccessAuditCategory.EXCEPTIONAL_FILE_ACCESS
    return AccessAuditCategory.REGISTRATION_CHANGES


@dataclass(frozen=True, slots=True)
class AccessAuditEvent:
    """Campos do ADR-008: usuario, acao, recurso, resultado, data e hora e correlacao.

    `details` leva os campos proprios do evento (motivo, validade, pessoa concedida,
    modo do arquivo) e so vai para a trilha de auditoria.
    """

    action: AccessAuditAction
    user_id: str
    resource_type: str
    resource_id: str
    occurred_at: datetime
    correlation_id: str | None = None
    folder_id: str | None = None
    file_id: str | None = None
    result: str = "success"
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def category(self) -> AccessAuditCategory:
        return category_of(self.action)
