"""Eventos de auditoria do tasks-api (SPEC-035, T017; SPEC-036, T013; D12)."""

from __future__ import annotations

import pytest

from tasks_api.domain.audit import (
    AuditAction,
    AuditCategory,
    AuditEvent,
    InvalidAuditEventError,
)


def _event(action: AuditAction, **metadata: object) -> AuditEvent:
    return AuditEvent(
        event_id="e-1",
        action=action,
        resource_type="task",
        resource_id="t-1",
        user_id="u-1",
        correlation_id="corr-1",
        metadata=dict(metadata),
    )


@pytest.mark.parametrize(
    "action",
    [
        AuditAction.TASK_CREATED,
        AuditAction.TASK_ASSIGNEE_CHANGED_BY_SYSTEM,
        AuditAction.REMINDER_DELETED_BY_SYSTEM,
        AuditAction.TASKS_PURGED,
        AuditAction.TASK_UPDATED,
        AuditAction.TASK_STATUS_CHANGED,
        AuditAction.TASK_RETURNED,
        AuditAction.REMINDER_DELETED,
    ],
)
def test_alteracoes_sao_da_categoria_de_cadastro(action: AuditAction) -> None:
    assert _event(action).category is AuditCategory.REGISTRATION_CHANGES


@pytest.mark.parametrize(
    ("action", "value"),
    [
        (AuditAction.TASK_ACCESS_DENIED, "TaskAccessDenied"),
        (AuditAction.ACCESS_TOKEN_VALIDATION_FAILED, "AccessTokenValidationFailed"),
        (AuditAction.ACCESS_FORBIDDEN, "AccessForbidden"),
    ],
)
def test_acessos_negados_sao_da_categoria_de_seguranca(action: AuditAction, value: str) -> None:
    event = _event(action)

    assert event.action.value == value
    assert event.category is AuditCategory.SECURITY


def test_evento_leva_identificadores() -> None:
    event = _event(AuditAction.TASK_CREATED, assigneeId="u-2", reminder=False)

    assert event.metadata == {"assigneeId": "u-2", "reminder": False}


@pytest.mark.parametrize("key", ["title", "description", "returnReason"])
def test_evento_com_conteudo_da_tarefa_e_recusado(key: str) -> None:
    with pytest.raises(InvalidAuditEventError):
        _event(AuditAction.TASK_RETURNED, **{key: "Conferir o estoque"})


def test_alteracoes_da_pessoa_tem_os_nomes_da_spec_036() -> None:
    assert [
        AuditAction.TASK_UPDATED.value,
        AuditAction.TASK_STATUS_CHANGED.value,
        AuditAction.TASK_RETURNED.value,
        AuditAction.REMINDER_DELETED.value,
    ] == ["TaskUpdated", "TaskStatusChanged", "TaskReturned", "ReminderDeleted"]
