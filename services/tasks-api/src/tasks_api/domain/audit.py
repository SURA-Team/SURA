"""Eventos de auditoria do Servico de Gerenciamento de Tarefas (ADR-008; D12 da SPEC-035
e da SPEC-036).

O evento registra usuario, acao, recurso, resultado, data e hora e identificador de
correlacao, conforme a secao 7 do HLD geral. Leva identificadores, nunca titulo, descricao
nem motivo da devolucao da tarefa, token, nome, e-mail ou telefone. O historico funcional da tarefa e
outra coisa e fica em `task_history` (ADR-029).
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
    """Acoes auditadas pelo tasks-api (D12)."""

    TASK_CREATED = "TaskCreated"
    TASK_ASSIGNEE_CHANGED_BY_SYSTEM = "TaskAssigneeChangedBySystem"
    REMINDER_DELETED_BY_SYSTEM = "ReminderDeletedBySystem"
    TASKS_PURGED = "TasksPurged"
    # Alteracoes feitas pela pessoa (SPEC-036).
    TASK_UPDATED = "TaskUpdated"
    TASK_STATUS_CHANGED = "TaskStatusChanged"
    TASK_RETURNED = "TaskReturned"
    REMINDER_DELETED = "ReminderDeleted"
    # Leitura recusada, na categoria `security`.
    TASK_ACCESS_DENIED = "TaskAccessDenied"
    # Acesso negado na rota, na categoria `security`, como no Chat e na Estrutura: o 401
    # e o 403 sao eventos distintos (`RN-AUTH-28`, `RN-AUTH-29`).
    ACCESS_TOKEN_VALIDATION_FAILED = "AccessTokenValidationFailed"
    ACCESS_FORBIDDEN = "AccessForbidden"


ACTION_CATEGORIES: dict[AuditAction, AuditCategory] = {
    AuditAction.TASK_CREATED: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.TASK_ASSIGNEE_CHANGED_BY_SYSTEM: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.REMINDER_DELETED_BY_SYSTEM: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.TASKS_PURGED: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.TASK_UPDATED: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.TASK_STATUS_CHANGED: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.TASK_RETURNED: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.REMINDER_DELETED: AuditCategory.REGISTRATION_CHANGES,
    AuditAction.TASK_ACCESS_DENIED: AuditCategory.SECURITY,
    AuditAction.ACCESS_TOKEN_VALIDATION_FAILED: AuditCategory.SECURITY,
    AuditAction.ACCESS_FORBIDDEN: AuditCategory.SECURITY,
}

# Conteudo da tarefa que nunca vai para a auditoria (D12).
FORBIDDEN_METADATA_KEYS = frozenset({"title", "description", "returnReason"})


class InvalidAuditEventError(ValueError):
    """Evento que levaria conteudo da tarefa para a auditoria."""


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """Evento de auditoria; a categoria vem da acao."""

    event_id: str
    action: AuditAction
    resource_type: str
    resource_id: str
    user_id: str | None
    correlation_id: str | None
    success: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if FORBIDDEN_METADATA_KEYS & set(self.metadata):
            raise InvalidAuditEventError(
                "A auditoria nao leva titulo, descricao nem motivo da devolucao (D12)."
            )

    @property
    def category(self) -> AuditCategory:
        return ACTION_CATEGORIES[self.action]
