"""Quem pode cada acao na tarefa (SPEC-036, T012; D5 a D9)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tasks_api.domain.task import Task, TaskStatus, new_task
from tasks_api.domain.task_actions import (
    ActionDecision,
    TaskRole,
    can_change_status,
    can_delete,
    can_edit,
    can_return,
    roles_of,
)

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)
CREATOR, ASSIGNEE, OTHER = "ana", "bruno", "carla"
TODO, IN_PROGRESS, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE
ALLOWED, NOT_ALLOWED = ActionDecision.ALLOWED, ActionDecision.NOT_ALLOWED
NO_CHANGE = ActionDecision.NO_CHANGE


def _assigned(status: TaskStatus = TODO) -> Task:
    task = new_task(
        task_id="t-1",
        title="Repor toalhas",
        created_by=CREATOR,
        assignee_id=ASSIGNEE,
        idempotency_key="k",
        now=NOW,
    )
    return replace(task, status=status, completed_at=NOW if status is DONE else None)


def _reminder(status: TaskStatus = TODO) -> Task:
    return replace(_assigned(status), assignee_id=CREATOR)


def _returned(status: TaskStatus = TODO) -> Task:
    return replace(
        _assigned(status),
        assignee_id=None,
        returned_by=ASSIGNEE,
        returned_at=NOW,
        return_reason="Estou de folga",
    )


# Papeis


def test_papeis_de_quem_pede() -> None:
    assert roles_of(_assigned(), CREATOR) == {TaskRole.CREATOR}
    assert roles_of(_assigned(), ASSIGNEE) == {TaskRole.ASSIGNEE}
    assert roles_of(_reminder(), CREATOR) == {TaskRole.CREATOR, TaskRole.ASSIGNEE}
    assert roles_of(_assigned(), OTHER) == frozenset()
    # Quem devolveu deixa de ter papel na tarefa.
    assert roles_of(_returned(), ASSIGNEE) == frozenset()


def test_so_o_nao_permitido_e_falso() -> None:
    assert bool(ALLOWED) and bool(NO_CHANGE)
    assert not NOT_ALLOWED


# Edicao (D6)


def test_so_quem_criou_edita() -> None:
    assert can_edit(_assigned(), CREATOR) is ALLOWED
    # Cenario 3.3: o responsavel nao edita.
    assert can_edit(_assigned(), ASSIGNEE) is NOT_ALLOWED
    assert can_edit(_assigned(), OTHER) is NOT_ALLOWED
    assert can_edit(_returned(), CREATOR) is ALLOWED
    # O servidor aceita a edicao da concluida (D6).
    assert can_edit(_assigned(DONE), CREATOR) is ALLOWED


# Status (tabela da D7)


@pytest.mark.parametrize(
    ("source", "target", "by_assignee", "by_creator"),
    [
        # Cenario 2.3: quem criou nao muda entre A fazer e Em andamento.
        (TODO, IN_PROGRESS, ALLOWED, NOT_ALLOWED),
        (IN_PROGRESS, TODO, ALLOWED, NOT_ALLOWED),
        (TODO, DONE, ALLOWED, ALLOWED),
        (IN_PROGRESS, DONE, ALLOWED, ALLOWED),
        (DONE, TODO, ALLOWED, ALLOWED),
        # Cenario 2.4: a concluida so volta para A fazer.
        (DONE, IN_PROGRESS, NOT_ALLOWED, NOT_ALLOWED),
        (TODO, TODO, NO_CHANGE, NO_CHANGE),
        (IN_PROGRESS, IN_PROGRESS, NO_CHANGE, NO_CHANGE),
        (DONE, DONE, NO_CHANGE, NO_CHANGE),
    ],
)
def test_transicoes_da_tarefa_atribuida(
    source: TaskStatus,
    target: TaskStatus,
    by_assignee: ActionDecision,
    by_creator: ActionDecision,
) -> None:
    task = _assigned(source)

    assert can_change_status(task, ASSIGNEE, target) is by_assignee
    assert can_change_status(task, CREATOR, target) is by_creator
    assert can_change_status(task, OTHER, target) is NOT_ALLOWED


def test_no_lembrete_a_mesma_pessoa_faz_tudo() -> None:
    assert can_change_status(_reminder(), CREATOR, IN_PROGRESS) is ALLOWED
    assert can_change_status(_reminder(IN_PROGRESS), CREATOR, DONE) is ALLOWED
    assert can_change_status(_reminder(DONE), CREATOR, TODO) is ALLOWED


def test_cenario_4_5_devolvida_e_concluida_e_reaberta_por_quem_criou() -> None:
    assert can_change_status(_returned(), CREATOR, DONE) is ALLOWED
    assert can_change_status(_returned(DONE), CREATOR, TODO) is ALLOWED
    # Sem responsavel, ninguem a poe em andamento; quem devolveu nao faz mais nada.
    assert can_change_status(_returned(), CREATOR, IN_PROGRESS) is NOT_ALLOWED
    assert can_change_status(_returned(), ASSIGNEE, DONE) is NOT_ALLOWED
    assert can_change_status(_returned(), ASSIGNEE, TODO) is NOT_ALLOWED


# Devolucao (D5)


def test_so_o_responsavel_devolve_a_nao_concluida() -> None:
    assert can_return(_assigned(), ASSIGNEE) is ALLOWED
    assert can_return(_assigned(IN_PROGRESS), ASSIGNEE) is ALLOWED
    assert can_return(_assigned(), CREATOR) is NOT_ALLOWED
    assert can_return(_assigned(), OTHER) is NOT_ALLOWED


def test_cenario_4_7_lembrete_concluida_e_devolvida_nao_se_devolvem() -> None:
    assert can_return(_reminder(), CREATOR) is NOT_ALLOWED
    assert can_return(_assigned(DONE), ASSIGNEE) is NOT_ALLOWED
    assert can_return(_returned(), ASSIGNEE) is NOT_ALLOWED
    assert can_return(_returned(), CREATOR) is NOT_ALLOWED


# Exclusao (D9)


def test_so_o_lembrete_e_excluido_por_quem_criou() -> None:
    assert can_delete(_reminder(), CREATOR) is ALLOWED
    assert can_delete(_reminder(DONE), CREATOR) is ALLOWED
    assert can_delete(_reminder(), OTHER) is NOT_ALLOWED


def test_cenario_5_3_atribuida_e_devolvida_nao_se_excluem() -> None:
    assert can_delete(_assigned(), CREATOR) is NOT_ALLOWED
    assert can_delete(_assigned(), ASSIGNEE) is NOT_ALLOWED
    assert can_delete(_returned(), CREATOR) is NOT_ALLOWED
