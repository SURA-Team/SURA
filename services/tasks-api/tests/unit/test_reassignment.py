"""Regra pura da troca automatica do responsavel (SPEC-035, T075; D10, DEC-035).

Casos do FR-017 (inativacao) e do FR-018 (transferencia), pelas linhas de "Transicoes"
do data-model.md. A tarefa devolvida (SPEC-036, T055; D13 e D19) fica no fim.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tasks_api.domain.history import HistoryReason
from tasks_api.domain.reassignment import (
    WITHOUT_ACTIVE_OWNER,
    Person,
    ReassignmentKind,
    decide_reassignment,
    decide_returned,
)
from tasks_api.domain.task import Task, TaskStatus

CREATED = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)

ANA = Person("ana", active=True, property_id="p-1", sector_id="s-1")
BRUNO = Person("bruno", active=True, property_id="p-1", sector_id="s-2")
GESTORA = Person("gestora", active=True, property_id="p-1", sector_id="s-9")
GESTOR_DE_ANA = Person("gestor-ana", active=True, property_id="p-1", sector_id="s-8")


def _inactive(person: Person) -> Person:
    return Person(person.id, active=False)


def _task(created_by: str = "ana", assignee_id: str | None = "bruno", **overrides: object) -> Task:
    task = Task(
        id="00000000-0000-0000-0000-000000000001",
        title="Trocar lampada",
        status=TaskStatus.TODO,
        created_by=created_by,
        assignee_id=assignee_id,
        idempotency_key="chave",
        created_at=CREATED,
        updated_at=CREATED,
        assignee_property_id="p-1",
        assignee_sector_id="s-1" if assignee_id == "ana" else "s-2",
        created_by_property_id="p-1",
        created_by_sector_id="s-1",
    )
    return replace(task, **overrides)  # type: ignore[arg-type]


def _decide(
    task: Task,
    *,
    assignee: Person,
    creator: Person,
    assignee_manager: Person | None = None,
    creator_manager: Person | None = None,
):  # type: ignore[no-untyped-def]
    return decide_reassignment(
        task,
        assignee=assignee,
        creator=creator,
        assignee_manager=assignee_manager,
        creator_manager=creator_manager,
        now=NOW,
    )


# --- Inativacao (FR-017) ----------------------------------------------------------------


def test_InativadoComGestorAtivoPassaAoGestor() -> None:
    result = _decide(_task(), assignee=_inactive(BRUNO), creator=ANA, assignee_manager=GESTORA)

    assert result.kind is ReassignmentKind.CHANGE_ASSIGNEE
    assert result.reason is HistoryReason.ASSIGNEE_INACTIVATED
    assert result.previous_assignee_id == "bruno"
    assert result.task.assignee_id == "gestora"
    assert (result.task.assignee_property_id, result.task.assignee_sector_id) == ("p-1", "s-9")
    assert result.task.updated_at == NOW
    assert result.warning is None


def test_InativadoSemGestorVoltaAQuemCriou() -> None:
    result = _decide(_task(), assignee=_inactive(BRUNO), creator=ANA)

    assert result.kind is ReassignmentKind.CHANGE_ASSIGNEE
    assert result.task.assignee_id == "ana"
    assert (result.task.assignee_property_id, result.task.assignee_sector_id) == ("p-1", "s-1")


def test_InativadoQueEOProprioGestorVoltaAQuemCriou() -> None:
    result = _decide(
        _task(), assignee=_inactive(BRUNO), creator=ANA, assignee_manager=_inactive(BRUNO)
    )

    assert result.task.assignee_id == "ana"


def test_InativadoComGestorInativoVoltaAQuemCriou() -> None:
    result = _decide(
        _task(), assignee=_inactive(BRUNO), creator=ANA, assignee_manager=_inactive(GESTORA)
    )

    assert result.task.assignee_id == "ana"


def test_QuemCriouTambemInativoPassaAoGestorDeQuemCriou() -> None:
    # DEC-035: resolvido com a propriedade e o setor de quem criou guardados na tarefa.
    result = _decide(
        _task(),
        assignee=_inactive(BRUNO),
        creator=_inactive(ANA),
        creator_manager=GESTOR_DE_ANA,
    )

    assert result.kind is ReassignmentKind.CHANGE_ASSIGNEE
    assert result.reason is HistoryReason.ASSIGNEE_INACTIVATED
    assert result.task.assignee_id == "gestor-ana"
    # Quem criou inativo fica com a propriedade e o setor ultimos conhecidos.
    assert (result.task.created_by_property_id, result.task.created_by_sector_id) == ("p-1", "s-1")


def test_QuemCriouTambemInativoESemGestorNaoMudaNadaEAvisa() -> None:
    task = _task()

    result = _decide(task, assignee=_inactive(BRUNO), creator=_inactive(ANA))

    assert result.kind is ReassignmentKind.NONE
    assert result.task == task
    assert result.warning == WITHOUT_ACTIVE_OWNER


def test_GestorDeQuemCriouSendoOProprioInativadoNaoMudaNada() -> None:
    task = _task()

    result = _decide(
        task,
        assignee=_inactive(BRUNO),
        creator=_inactive(ANA),
        creator_manager=_inactive(BRUNO),
    )

    assert result.kind is ReassignmentKind.NONE
    assert result.warning == WITHOUT_ACTIVE_OWNER


def test_GestorAtivoDoResponsavelVemAntesDeQuemCriou() -> None:
    result = _decide(
        _task(),
        assignee=_inactive(BRUNO),
        creator=_inactive(ANA),
        assignee_manager=GESTORA,
        creator_manager=GESTOR_DE_ANA,
    )

    assert result.task.assignee_id == "gestora"


def test_LembreteDoInativadoEExcluido() -> None:
    reminder = _task(created_by="ana", assignee_id="ana")

    result = _decide(reminder, assignee=_inactive(ANA), creator=_inactive(ANA))

    assert result.kind is ReassignmentKind.DELETE_REMINDER
    assert result.reason is HistoryReason.ASSIGNEE_INACTIVATED
    assert result.task.deleted_at == NOW
    assert result.task.deletion_reason == "assignee_inactivated"
    assert result.task.assignee_id == "ana"


# --- Transferencia (FR-018) -------------------------------------------------------------


def test_TransferidoComTarefaDeOutraPessoaVoltaAQuemCriou() -> None:
    transferred = Person("bruno", active=True, property_id="p-2", sector_id="s-5")

    result = _decide(_task(), assignee=transferred, creator=ANA)

    assert result.kind is ReassignmentKind.CHANGE_ASSIGNEE
    assert result.reason is HistoryReason.ASSIGNEE_TRANSFERRED
    assert result.previous_assignee_id == "bruno"
    assert result.task.assignee_id == "ana"
    assert (result.task.assignee_property_id, result.task.assignee_sector_id) == ("p-1", "s-1")


def test_TransferidoComLembreteFicaComEleESoAtualizaAPropriedade() -> None:
    reminder = _task(created_by="ana", assignee_id="ana")
    transferred = Person("ana", active=True, property_id="p-2", sector_id="s-5")

    result = _decide(reminder, assignee=transferred, creator=transferred)

    assert result.kind is ReassignmentKind.UPDATE_LINKS
    assert result.task.assignee_id == "ana"
    assert (result.task.assignee_property_id, result.task.assignee_sector_id) == ("p-2", "s-5")
    assert (result.task.created_by_property_id, result.task.created_by_sector_id) == ("p-2", "s-5")
    assert result.task.updated_at == CREATED
    assert result.reason is None


def test_TransferidoComQuemCriouInativoNaoMudaNadaEAvisa() -> None:
    # Caso fora do data-model.md: ponto levado ao Tech Lead.
    transferred = Person("bruno", active=True, property_id="p-2", sector_id="s-5")
    task = _task()

    result = _decide(task, assignee=transferred, creator=_inactive(ANA))

    assert result.kind is ReassignmentKind.NONE
    assert result.warning == WITHOUT_ACTIVE_OWNER


# --- So a propriedade e o setor guardados -----------------------------------------------


def test_AtivoNaMesmaPropriedadeComSetorNovoSoAtualizaOSetor() -> None:
    moved = Person("bruno", active=True, property_id="p-1", sector_id="s-7")

    result = _decide(_task(), assignee=moved, creator=ANA)

    assert result.kind is ReassignmentKind.UPDATE_LINKS
    assert result.task.assignee_id == "bruno"
    assert result.task.assignee_sector_id == "s-7"
    assert result.task.updated_at == CREATED


def test_LembreteComPropriedadeNulaRecebeAPropriedadeSemTransferencia() -> None:
    # Lembrete criado em T036, sem propriedade guardada.
    reminder = _task(
        created_by="ana",
        assignee_id="ana",
        assignee_property_id=None,
        assignee_sector_id=None,
        created_by_property_id=None,
        created_by_sector_id=None,
    )

    result = _decide(reminder, assignee=ANA, creator=ANA)

    assert result.kind is ReassignmentKind.UPDATE_LINKS
    assert result.reason is None
    assert (result.task.assignee_property_id, result.task.assignee_sector_id) == ("p-1", "s-1")
    assert (result.task.created_by_property_id, result.task.created_by_sector_id) == ("p-1", "s-1")


def test_QuemCriouAtivoTemOVinculoGuardadoAtualizado() -> None:
    ana_moved = Person("ana", active=True, property_id="p-3", sector_id="s-4")

    result = _decide(_task(), assignee=BRUNO, creator=ana_moved)

    assert result.kind is ReassignmentKind.UPDATE_LINKS
    assert (result.task.created_by_property_id, result.task.created_by_sector_id) == ("p-3", "s-4")
    assert result.task.assignee_id == "bruno"


def test_SemMudancaNaoFazNada() -> None:
    task = _task()

    result = _decide(task, assignee=BRUNO, creator=ANA)

    assert result.kind is ReassignmentKind.NONE
    assert result.task == task
    assert result.warning is None


# --- Tarefa devolvida (SPEC-036, D13) -----------------------------------------------------


def _returned() -> Task:
    return _task(
        assignee_id=None,
        assignee_property_id=None,
        assignee_sector_id=None,
        returned_by="bruno",
        returned_at=CREATED,
        return_reason="Estou de folga",
    )


def test_DevolvidaComQuemCriouInativadoPassaAoGestorELimpaADevolucao() -> None:
    result = decide_returned(
        _returned(), creator=_inactive(ANA), creator_manager=GESTOR_DE_ANA, now=NOW
    )

    assert result.kind is ReassignmentKind.CHANGE_ASSIGNEE
    assert result.reason is HistoryReason.CREATOR_INACTIVATED
    assert result.previous_assignee_id is None
    assert result.task == _task(
        assignee_id="gestor-ana", assignee_sector_id="s-8", updated_at=NOW
    )


@pytest.mark.parametrize("manager", [None, _inactive(GESTOR_DE_ANA), ANA])
def test_DevolvidaSemGestorAtivoNaoMudaNadaEAvisa(manager: Person | None) -> None:
    # O ultimo caso e o de quem criou sendo o proprio gestor do setor.
    result = decide_returned(_returned(), creator=_inactive(ANA), creator_manager=manager, now=NOW)

    assert result.kind is ReassignmentKind.NONE
    assert result.task == _returned()
    assert result.warning == WITHOUT_ACTIVE_OWNER


def test_DevolvidaComQuemCriouTransferidoSoAtualizaOVinculoGuardado() -> None:
    transferred = Person("ana", active=True, property_id="p-2", sector_id="s-5")

    result = decide_returned(
        _returned(), creator=transferred, creator_manager=GESTOR_DE_ANA, now=NOW
    )

    assert result.kind is ReassignmentKind.UPDATE_LINKS
    assert result.task == replace(
        _returned(), created_by_property_id="p-2", created_by_sector_id="s-5"
    )


def test_DevolvidaComQuemCriouNoMesmoVinculoNaoMuda() -> None:
    result = decide_returned(_returned(), creator=ANA, creator_manager=None, now=NOW)

    assert result.kind is ReassignmentKind.NONE
    assert result.warning is None
