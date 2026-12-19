"""Historico da tarefa (SPEC-035, T016; SPEC-036, T013; data-model.md, `task_history`)."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, date, datetime, time

import pytest

from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    HistoryReason,
    InvalidHistoryEntryError,
    assignee_changes,
    creation_entry,
    deletion_changes,
    return_changes,
    status_changes,
    update_changes,
)
from tasks_api.domain.task import SourceType, Task, TaskSource, TaskStatus, new_task

NOW = datetime(2026, 12, 8, 18, 0, tzinfo=UTC)
FIELDS = ["title", "description", "assigneeId", "dueDate", "dueTime", "status", "source"]


def test_criacao_registra_os_valores_iniciais_com_from_nulo() -> None:
    task = new_task(
        task_id="t-1",
        title="Conferir o estoque",
        description="Na despensa",
        created_by="u-1",
        assignee_id="u-2",
        due_date=date(2026, 12, 10),
        due_time=time(9, 30),
        idempotency_key="k",
        now=NOW,
    )

    entry = creation_entry(task, correlation_id="corr-1")

    assert entry.action is HistoryAction.CREATED
    assert entry.actor_type is ActorType.USER
    assert entry.actor_id == "u-1"
    assert entry.occurred_at == NOW
    assert entry.correlation_id == "corr-1"
    assert [item["field"] for item in entry.changes] == FIELDS
    assert all(item["from"] is None for item in entry.changes)
    assert {item["field"]: item["to"] for item in entry.changes} == {
        "title": "Conferir o estoque",
        "description": "Na despensa",
        "assigneeId": "u-2",
        "dueDate": "2026-12-10",
        "dueTime": "09:30",
        "status": "todo",
        "source": None,
    }


def test_origem_entra_so_com_os_identificadores() -> None:
    # Cenario 4.4: nenhum texto alem dos campos da tarefa entra em `changes`.
    message_text = "Texto da mensagem que nao pode ir ao historico"
    task = new_task(
        task_id="t-1",
        title="Comprar toalhas",
        created_by="u-1",
        idempotency_key="k",
        now=NOW,
        source=TaskSource(SourceType.CHAT_MESSAGE, "conv-1", "msg-1"),
    )

    entry = creation_entry(task, correlation_id=None)

    source = next(item["to"] for item in entry.changes if item["field"] == "source")
    assert source == {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-1"}
    assert message_text not in json.dumps(entry.changes)
    assert all(set(item) == {"field", "from", "to"} for item in entry.changes)


def test_troca_pelo_sistema_leva_o_anterior_e_o_novo() -> None:
    entry = HistoryEntry(
        task_id="t-1",
        action=HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM,
        actor_type=ActorType.SYSTEM,
        occurred_at=NOW,
        changes=assignee_changes("u-2", "u-9"),
        reason=HistoryReason.ASSIGNEE_INACTIVATED,
    )

    assert entry.changes == ({"field": "assigneeId", "from": "u-2", "to": "u-9"},)


def test_item_de_usuario_sem_autor_e_recusado() -> None:
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            task_id="t-1",
            action=HistoryAction.CREATED,
            actor_type=ActorType.USER,
            occurred_at=NOW,
            changes=(),
        )


def test_troca_do_sistema_sem_motivo_e_recusada() -> None:
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            task_id="t-1",
            action=HistoryAction.DELETED_BY_SYSTEM,
            actor_type=ActorType.SYSTEM,
            occurred_at=NOW,
            changes=(),
        )


def test_criacao_com_motivo_e_recusada() -> None:
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            task_id="t-1",
            action=HistoryAction.CREATED,
            actor_type=ActorType.USER,
            actor_id="u-1",
            occurred_at=NOW,
            changes=(),
            reason=HistoryReason.ASSIGNEE_TRANSFERRED,
        )


# Alteracoes da pessoa (SPEC-036, D12)


def _assigned(**values: object) -> Task:
    task = new_task(
        task_id="t-1",
        title="Repor toalhas",
        created_by="u-1",
        assignee_id="u-2",
        due_date=date(2026, 12, 10),
        due_time=time(0, 0),
        idempotency_key="k",
        now=NOW,
    )
    return replace(task, **values)


def test_edicao_registra_so_os_campos_que_mudaram() -> None:
    previous = _assigned()
    updated = replace(previous, title="Repor lencois", due_date=date(2026, 12, 11), due_time=None)

    assert update_changes(previous, updated) == (
        {"field": "title", "from": "Repor toalhas", "to": "Repor lencois"},
        {"field": "dueDate", "from": "2026-12-10", "to": "2026-12-11"},
        # A meia-noite e uma hora, e nao a falta dela.
        {"field": "dueTime", "from": "00:00", "to": None},
    )


def test_edicao_da_descricao_e_do_responsavel() -> None:
    previous = _assigned()
    updated = replace(previous, description="Na despensa", assignee_id="u-3")

    assert update_changes(previous, updated) == (
        {"field": "description", "from": None, "to": "Na despensa"},
        {"field": "assigneeId", "from": "u-2", "to": "u-3"},
    )


def test_edicao_sem_mudanca_nao_tem_itens() -> None:
    # Versao, propriedade e setor guardados nao sao campos do historico.
    previous = _assigned()

    assert update_changes(previous, replace(previous, version=2, assignee_sector_id="s-9")) == ()


def test_conclusao_e_reabertura_levam_status_e_completed_at() -> None:
    previous = _assigned()
    done = replace(previous, status=TaskStatus.DONE, completed_at=NOW)

    assert status_changes(previous, done) == (
        {"field": "status", "from": "todo", "to": "done"},
        {"field": "completedAt", "from": None, "to": NOW.isoformat()},
    )
    assert status_changes(done, previous) == (
        {"field": "status", "from": "done", "to": "todo"},
        {"field": "completedAt", "from": NOW.isoformat(), "to": None},
    )


def test_andamento_leva_so_o_status() -> None:
    previous = _assigned()

    assert status_changes(previous, replace(previous, status=TaskStatus.IN_PROGRESS)) == (
        {"field": "status", "from": "todo", "to": "inProgress"},
    )


def test_devolucao_leva_o_motivo_em_changes() -> None:
    previous = _assigned(status=TaskStatus.IN_PROGRESS)
    returned = replace(
        previous,
        assignee_id=None,
        status=TaskStatus.TODO,
        returned_by="u-2",
        returned_at=NOW,
        return_reason="Estou de folga",
    )

    assert return_changes(previous, returned) == (
        {"field": "assigneeId", "from": "u-2", "to": None},
        {"field": "status", "from": "inProgress", "to": "todo"},
        {"field": "returnedById", "from": None, "to": "u-2"},
        {"field": "returnReason", "from": None, "to": "Estou de folga"},
    )


def test_exclusao_do_lembrete_leva_o_momento() -> None:
    previous = _assigned(assignee_id="u-1")

    assert deletion_changes(previous, replace(previous, deleted_at=NOW)) == (
        {"field": "deletedAt", "from": None, "to": NOW.isoformat()},
    )


@pytest.mark.parametrize(
    "action",
    [
        HistoryAction.UPDATED,
        HistoryAction.STATUS_CHANGED,
        HistoryAction.RETURNED,
        HistoryAction.DELETED,
    ],
)
def test_alteracao_da_pessoa_leva_o_autor_e_nenhum_motivo_do_sistema(
    action: HistoryAction,
) -> None:
    entry = HistoryEntry(
        task_id="t-1",
        action=action,
        actor_type=ActorType.USER,
        actor_id="u-1",
        occurred_at=NOW,
        changes=(),
    )

    assert entry.reason is None
    with pytest.raises(InvalidHistoryEntryError):
        replace(entry, reason=HistoryReason.CREATOR_INACTIVATED)


def test_devolvida_passada_ao_gestor_de_quem_criou() -> None:
    entry = HistoryEntry(
        task_id="t-1",
        action=HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM,
        actor_type=ActorType.SYSTEM,
        occurred_at=NOW,
        changes=assignee_changes(None, "u-9"),
        reason=HistoryReason.CREATOR_INACTIVATED,
    )

    assert entry.changes == ({"field": "assigneeId", "from": None, "to": "u-9"},)
    assert entry.reason == "creator_inactivated"
