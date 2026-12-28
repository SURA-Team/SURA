"""Preenchimento do texto buscavel das tarefas antigas (SPEC-039, T006; D2).

As tarefas criadas ou editadas depois da migracao `tar004a` ja tem o texto, gravado junto
com elas. As de antes recebem por aqui, em lotes, cada um na sua transacao, sem tocar em
`version` nem em `updated_at`. A tarefa editada no meio do lote nao tem o texto trocado
pelo antigo (`fill_search_text` so grava onde ainda nao ha texto). Termina quando nao
resta nenhuma; rodar de novo nao muda nada.
"""

from __future__ import annotations

from dataclasses import dataclass

from tasks_api.application.ports.repositories import UnitOfWork

BATCH_SIZE = 500


@dataclass(frozen=True, slots=True)
class BackfillReport:
    filled: int
    batches: int


class BackfillSearchText:
    def __init__(self, unit_of_work: UnitOfWork, *, batch_size: int = BATCH_SIZE) -> None:
        self._unit_of_work = unit_of_work
        self._batch_size = batch_size

    def run(self) -> BackfillReport:
        filled = batches = 0
        after_id: str | None = None
        while True:
            with self._unit_of_work() as repos:
                tasks = repos.tasks.list_without_search_text(
                    after_id=after_id, limit=self._batch_size
                )
                filled += sum(repos.tasks.fill_search_text(task) for task in tasks)
            if not tasks:
                break
            batches += 1
            after_id = tasks[-1].id
            if len(tasks) < self._batch_size:
                break
        return BackfillReport(filled=filled, batches=batches)
