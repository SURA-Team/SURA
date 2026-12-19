"""Blocos e secoes de Minhas tarefas (SPEC-036, D3; data-model.md, "Derivados").

So as regras puras: a consulta de cada bloco fica no repositorio, e o grupo e a ordem dos
prazos, em `task.py` (D11).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum

from tasks_api.domain.task import Task, is_returned

# As concluidas ha mais tempo nao aparecem em Minhas tarefas (FR-004). Conta como instante,
# e nao como dia do calendario (D3).
COMPLETED_WINDOW = timedelta(days=30)


class TaskBox(StrEnum):
    """Bloco, com os valores do contrato; na tela, cada um e uma aba (DEC-052 q1)."""

    REMINDERS = "reminders"
    RECEIVED = "received"
    SENT = "sent"


class TaskSection(StrEnum):
    """Parte do bloco: as abertas ou as concluidas recentes."""

    OPEN = "open"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class BoxCounts:
    """Quantidade de itens de cada grupo do bloco inteiro, e a de concluidas recentes."""

    overdue: int = 0
    today: int = 0
    upcoming: int = 0
    no_due_date: int = 0
    completed: int = 0

    def total(self, section: TaskSection) -> int:
        if section is TaskSection.COMPLETED:
            return self.completed
        return self.overdue + self.today + self.upcoming + self.no_due_date


def shown_person_id(box: TaskBox, task: Task) -> str | None:
    """A pessoa que o item mostra no bloco (cenario 1.4; D10 e D22).

    Em Recebidas, quem criou; em Enviadas, o responsavel ou, na devolvida, quem devolveu;
    em Lembretes, ninguem.
    """

    if box is TaskBox.RECEIVED:
        return task.created_by
    if box is TaskBox.SENT:
        return task.returned_by if is_returned(task) else task.assignee_id
    return None
