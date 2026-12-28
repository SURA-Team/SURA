"""Caso de uso `getTaskSummary`: o resumo da tarefa para o aviso do Chat (SPEC-030, T073).

Operacao interna, chamada so pelo Servico de Chat com o token de servico (ADR-031). Devolve
o titulo, quem criou, quando e a origem, e nada mais: nem descricao, nem responsavel, nem
prazo, nem status. Quem pode pedir o aviso e decisao do Chat, que compara `created_by` com
quem pede (pesquisa R7 da SPEC-030). O aviso leva o titulo a todos da conversa, e so quem
criou pode ver o lembrete (ADR-047, item 4): por isso o lembrete da a mesma resposta da
tarefa inexistente e da excluida (`TaskNotFoundError`).
"""

from __future__ import annotations

from tasks_api.application.errors import TaskNotFoundError
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.domain.task import Task


class GetTaskSummary:
    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    def __call__(self, task_id: str) -> Task:
        with self._unit_of_work() as repos:
            task = repos.tasks.get(task_id)
        if task is None or task.deleted_at is not None or task.reminder:
            raise TaskNotFoundError
        return task
