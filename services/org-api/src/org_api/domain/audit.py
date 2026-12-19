"""Eventos de auditoria de Estrutura Organizacional.

O evento registra usuario, acao, recurso, resultado, data e hora e identificador de
correlacao, conforme a secao 7 do HLD geral e o ADR-008. Nunca recebe token, senha ou
outro segredo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class AuditCategory(str, Enum):
    """Categorias de auditoria do ADR-008 usadas por este servico."""

    REGISTRATION_CHANGES = "registration_changes"
    SECURITY = "security"


class AuditAction(str, Enum):
    """Acoes auditadas sobre propriedades, setores, cargos e os setores de um tipo de propriedade."""

    PROPERTY_CREATED = "PropertyCreated"
    PROPERTY_UPDATED = "PropertyUpdated"
    PROPERTY_INACTIVATED = "PropertyInactivated"
    PROPERTY_PHOTO_LINK_FAILED = "PropertyPhotoLinkFailed"
    PROPERTY_PHOTO_UNLINK_FAILED = "PropertyPhotoUnlinkFailed"
    PROPERTY_ACTIVATED = "PropertyActivated"
    # Troca da lista de responsaveis da propriedade (SPEC-013, research D8).
    PROPERTY_MANAGERS_CHANGED = "PropertyManagersChanged"
    # Responsaveis do setor na propriedade: troca e encerramento automatico (SPEC-009, D10).
    PROPERTY_SECTOR_MANAGERS_REPLACED = "PropertySectorManagersReplaced"
    PROPERTY_SECTOR_MANAGERS_ENDED = "PropertySectorManagersEnded"
    JOB_TITLE_CREATED = "JobTitleCreated"
    JOB_TITLE_UPDATED = "JobTitleUpdated"
    JOB_TITLE_ACTIVATED = "JobTitleActivated"
    JOB_TITLE_INACTIVATED = "JobTitleInactivated"
    JOB_TITLE_DELETED = "JobTitleDeleted"
    JOB_TITLE_PARENT_UPDATED = "JobTitleParentUpdated"
    SECTOR_CREATED = "SectorCreated"
    SECTOR_UPDATED = "SectorUpdated"
    SECTOR_INACTIVATED = "SectorInactivated"
    SECTOR_ACTIVATED = "SectorActivated"
    PROPERTY_TYPE_SECTORS_REPLACED = "PropertyTypeSectorsReplaced"
    SECTOR_JOB_TITLES_REPLACED = "SectorJobTitlesReplaced"
    SECTORS_REPORT_EXPORTED = "SectorsReportExported"
    # Convites cancelados, ou talvez cancelados, sem a estrutura mudar (SPEC-010, D13 e D22).
    INVITATION_CANCELLATION_WITHOUT_STRUCTURE_CHANGE = (
        "InvitationCancellationWithoutStructureChange"
    )
    # Historico do setor na propriedade em CSV (SPEC-012, D9).
    PROPERTY_SECTOR_HISTORY_EXPORTED = "PropertySectorHistoryExported"
    # Acesso negado, na categoria `security`: o 401 e o 403 sao eventos distintos
    # (`RN-AUTH-28`, `RN-AUTH-29`, TASK-AUTH-028).
    ACCESS_TOKEN_VALIDATION_FAILED = "AccessTokenValidationFailed"
    ACCESS_FORBIDDEN = "AccessForbidden"


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """Evento de auditoria; por padrao, da categoria "Alteracoes de cadastro"."""

    event_id: str
    action: AuditAction
    resource_type: str
    resource_id: str
    user_id: str | None
    correlation_id: str | None
    success: bool = True
    category: AuditCategory = AuditCategory.REGISTRATION_CHANGES
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
