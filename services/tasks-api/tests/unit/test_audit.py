"""Eventos de auditoria do tasks-api (SPEC-035, T017; D12)."""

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
    ],
)
def test_alteracoes_sao_da_categoria_de_cadastro(action: AuditAction) -> None:
    assert _event(action).category is AuditCategory.REGISTRATION_CHANGES


def test_leitura_recusada_e_da_categoria_de_seguranca() -> None:
    event = _event(AuditAction.TASK_ACCESS_DENIED)

    assert event.action.value == "TaskAccessDenied"
    assert event.category is AuditCategory.SECURITY


def test_evento_leva_identificadores() -> None:
    event = _event(AuditAction.TASK_CREATED, assigneeId="u-2", reminder=False)

    assert event.metadata == {"assigneeId": "u-2", "reminder": False}


@pytest.mark.parametrize("key", ["title", "description"])
def test_evento_com_titulo_ou_descricao_e_recusado(key: str) -> None:
    with pytest.raises(InvalidAuditEventError):
        _event(AuditAction.TASK_CREATED, **{key: "Conferir o estoque"})
