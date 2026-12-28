"""Porta do Gerenciamento de Tarefas para o aviso "criou a tarefa" (SPEC-030, T074).

O Chat confere a tarefa por API, nunca pelo banco do outro servico (ADR-001). O resumo
traz so o necessario para a regra do aviso (pesquisa R7).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class TaskSummary:
    """Resumo de `getTaskSummary`. `source_conversation_id` e nulo sem origem no Chat."""

    id: str
    title: str
    created_by_id: str
    created_at: datetime
    source_conversation_id: str | None = None


class TasksClient(Protocol):
    def get_task_summary(self, task_id: str, correlation_id: str | None) -> TaskSummary | None:
        """O resumo da tarefa; `None` quando o servico responde 404.

        Sem resposta, ou com resposta fora do contrato: `DependencyUnavailableError`.
        """
        ...
