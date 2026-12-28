"""Regra pura da troca automatica do responsavel (SPEC-035, D10, DEC-035, ADR-046).

Recebe a tarefa, a situacao e o vinculo atuais do responsavel e de quem criou, e os
gestores organizacionais ja resolvidos, e decide o que muda. Segue as linhas de
"Transicoes" do data-model.md:

- responsavel inativado, lembrete dele: o lembrete e excluido;
- responsavel inativado, tarefa de outra pessoa: passa ao gestor ativo do responsavel;
  sem ele, ou sendo o proprio inativado, volta a quem criou; com quem criou tambem
  inativo, passa ao gestor ativo de quem criou; sem ele, nada muda, com o aviso
  `task_without_active_owner`;
- responsavel ativo em outra propriedade: a tarefa de outra pessoa volta a quem criou, e
  o lembrete fica com ele, so com a propriedade e o setor guardados atualizados;
- responsavel ativo na mesma propriedade: so o setor guardado e atualizado;
- quem criou, ativo: a propriedade e o setor dele guardados sao atualizados.

A tarefa devolvida, sem responsavel, fica fora dessas linhas e tem as dela (SPEC-036, D13):

- quem criou inativado: passa ao gestor ativo dele e deixa de estar devolvida; sem gestor,
  nada muda, com o mesmo aviso;
- quem criou ativo, inclusive transferido: so a propriedade e o setor dele guardados (D19).

A atualizacao so da propriedade e do setor guardados nao gera historico nem auditoria.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from tasks_api.domain.history import HistoryReason
from tasks_api.domain.task import Task

# Aviso no log quando a tarefa fica sem dono ativo (DEC-035).
WITHOUT_ACTIVE_OWNER = "task_without_active_owner"


@dataclass(frozen=True, slots=True)
class Person:
    """Situacao e vinculo oficial atuais de um colaborador, do diretorio de Usuarios.

    O inativado volta sem propriedade nem setor (`lookupUserDirectory`).
    """

    id: str
    active: bool
    property_id: str | None = None
    sector_id: str | None = None


class ReassignmentKind(StrEnum):
    NONE = "none"
    UPDATE_LINKS = "update_links"
    CHANGE_ASSIGNEE = "change_assignee"
    DELETE_REMINDER = "delete_reminder"


@dataclass(frozen=True, slots=True)
class Reassignment:
    """O que muda na tarefa; `task` e a tarefa ja com a mudanca aplicada."""

    kind: ReassignmentKind
    task: Task
    reason: HistoryReason | None = None
    previous_assignee_id: str | None = None
    warning: str | None = None


def decide_reassignment(
    task: Task,
    *,
    assignee: Person,
    creator: Person,
    assignee_manager: Person | None,
    creator_manager: Person | None,
    now: datetime,
) -> Reassignment:
    """Decide a troca da tarefa aberta e nao excluida.

    `assignee_manager` e o gestor resolvido com a propriedade e o setor guardados do
    responsavel, e `creator_manager`, com os de quem criou; `None` quando nao ha gestor.
    No lembrete, `creator` e o proprio responsavel.
    """

    if not assignee.active:
        return _assignee_inactivated(task, assignee, creator, assignee_manager, creator_manager, now)

    if task.assignee_property_id is not None and assignee.property_id != task.assignee_property_id:
        return _assignee_transferred(task, assignee, creator, now)

    # Ativo na mesma propriedade, ou lembrete sem propriedade guardada (T036): a
    # propriedade guardada e preenchida sem ser tratada como transferencia.
    updated = _with_links(
        replace(
            task,
            assignee_property_id=assignee.property_id,
            assignee_sector_id=assignee.sector_id,
        ),
        creator,
    )
    return _links_only(task, updated)


def decide_returned(
    task: Task, *, creator: Person, creator_manager: Person | None, now: datetime
) -> Reassignment:
    """Decide a troca da tarefa devolvida aberta, que quem criou conduz (SPEC-036, D13).

    `creator_manager` e o gestor resolvido com a propriedade e o setor guardados de quem
    criou; `None` quando nao ha gestor.
    """

    if creator.active:
        return _links_only(task, _with_links(task, creator))
    if not _usable(creator_manager, creator):
        return Reassignment(kind=ReassignmentKind.NONE, task=task, warning=WITHOUT_ACTIVE_OWNER)

    assert creator_manager is not None
    no_longer_returned = replace(task, returned_by=None, returned_at=None, return_reason=None)
    return _change_assignee(
        no_longer_returned, creator_manager, creator, HistoryReason.CREATOR_INACTIVATED, now
    )


def _assignee_inactivated(
    task: Task,
    assignee: Person,
    creator: Person,
    assignee_manager: Person | None,
    creator_manager: Person | None,
    now: datetime,
) -> Reassignment:
    if task.reminder:
        return Reassignment(
            kind=ReassignmentKind.DELETE_REMINDER,
            task=replace(
                task,
                deleted_at=now,
                deletion_reason=HistoryReason.ASSIGNEE_INACTIVATED.value,
                updated_at=now,
            ),
            reason=HistoryReason.ASSIGNEE_INACTIVATED,
            previous_assignee_id=task.assignee_id,
        )

    if _usable(assignee_manager, assignee):
        assert assignee_manager is not None
        new_assignee = assignee_manager
    elif creator.active:
        new_assignee = creator
    elif _usable(creator_manager, assignee):
        assert creator_manager is not None
        new_assignee = creator_manager
    else:
        return Reassignment(kind=ReassignmentKind.NONE, task=task, warning=WITHOUT_ACTIVE_OWNER)

    return _change_assignee(task, new_assignee, creator, HistoryReason.ASSIGNEE_INACTIVATED, now)


def _assignee_transferred(
    task: Task, assignee: Person, creator: Person, now: datetime
) -> Reassignment:
    if task.reminder:
        updated = _with_links(
            replace(
                task,
                assignee_property_id=assignee.property_id,
                assignee_sector_id=assignee.sector_id,
            ),
            creator,
        )
        return _links_only(task, updated)

    if not creator.active:
        # PENDENTE (Tech Lead): o data-model.md nao preve a transferencia com quem criou
        # inativo; devolver a ele faria a tarefa virar lembrete de um inativo e ser
        # excluida na passagem seguinte. Ate a decisao, nada muda, com o aviso.
        return Reassignment(kind=ReassignmentKind.NONE, task=task, warning=WITHOUT_ACTIVE_OWNER)

    return _change_assignee(task, creator, creator, HistoryReason.ASSIGNEE_TRANSFERRED, now)


def _change_assignee(
    task: Task, new_assignee: Person, creator: Person, reason: HistoryReason, now: datetime
) -> Reassignment:
    updated = _with_links(
        replace(
            task,
            assignee_id=new_assignee.id,
            assignee_property_id=new_assignee.property_id,
            assignee_sector_id=new_assignee.sector_id,
            updated_at=now,
        ),
        creator,
    )
    return Reassignment(
        kind=ReassignmentKind.CHANGE_ASSIGNEE,
        task=updated,
        reason=reason,
        previous_assignee_id=task.assignee_id,
    )


def _usable(manager: Person | None, inactivated: Person) -> bool:
    """Gestor ativo e diferente do proprio inativado."""

    return manager is not None and manager.active and manager.id != inactivated.id


def _with_links(task: Task, creator: Person) -> Task:
    """Propriedade e setor guardados de quem criou, so enquanto ele esta ativo."""

    if not creator.active:
        return task
    return replace(
        task,
        created_by_property_id=creator.property_id,
        created_by_sector_id=creator.sector_id,
    )


def _links_only(original: Task, updated: Task) -> Reassignment:
    if updated == original:
        return Reassignment(kind=ReassignmentKind.NONE, task=original)
    return Reassignment(kind=ReassignmentKind.UPDATE_LINKS, task=updated)
