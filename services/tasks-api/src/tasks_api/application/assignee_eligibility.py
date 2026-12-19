"""Conferencia do colega escolhido como responsavel (SPEC-035, D5; SPEC-036, D21).

Vale na criacao e na troca do responsavel. Uma chamada a `lookupUserDirectory` com quem
criou e o responsavel: o responsavel precisa existir, estar ativo e ter a mesma propriedade
de quem criou; senao, `assigneeId`/`assignee_not_eligible`, a mesma resposta nos tres casos,
para nao revelar qual e (FR-007 da SPEC-035). Quem chama o faz fora da transacao, para nao
segurar o banco enquanto espera outro servico.
"""

from __future__ import annotations

from dataclasses import replace

from tasks_api.application.errors import InvalidFieldError
from tasks_api.application.ports.user_directory import UserDirectory
from tasks_api.domain.task import REASON_ASSIGNEE_NOT_ELIGIBLE, Task


def with_eligible_assignee(users: UserDirectory, task: Task, correlation_id: str | None) -> Task:
    """Confere o colega de `task.assignee_id` e guarda a propriedade e o setor dos dois
    (DEC-035). Sem Usuarios, `DependencyUnavailableError` (HTTP 503)."""

    assert task.assignee_id is not None, "so a tarefa atribuida passa por aqui"
    found = {
        entry.id: entry
        for entry in users.lookup([task.created_by, task.assignee_id], correlation_id)
    }
    creator = found.get(task.created_by)
    assignee = found.get(task.assignee_id)
    if (
        creator is None
        or assignee is None
        or not assignee.active
        or assignee.property_id is None
        or assignee.property_id != creator.property_id
    ):
        raise InvalidFieldError("assigneeId", REASON_ASSIGNEE_NOT_ELIGIBLE)

    return replace(
        task,
        assignee_property_id=assignee.property_id,
        assignee_sector_id=assignee.sector_id,
        created_by_property_id=creator.property_id,
        created_by_sector_id=creator.sector_id,
    )
