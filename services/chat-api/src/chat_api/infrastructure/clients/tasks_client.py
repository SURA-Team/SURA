"""Cliente de `getTaskSummary` do contrato de Gerenciamento de Tarefas (SPEC-030, T074).

Operacao interna sem credencial de usuario, com o Chat como consumidor e o token de
servico para `gerenciamento-de-tarefas` (ADR-031), que `InternalHttpCaller` envia. O 404
e resposta valida (tarefa inexistente, excluida ou lembrete); o resto vira
indisponibilidade.
O titulo da tarefa nunca vai ao log.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import quote

import httpx

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.tasks_client import TaskSummary
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

TASK_SUMMARY_PATH = "tasks/{}/summary"


class TasksApiClient:
    """Implementa a porta `TasksClient` sobre o Gerenciamento de Tarefas."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def get_task_summary(self, task_id: str, correlation_id: str | None) -> TaskSummary | None:
        response = self._caller.get(
            TASK_SUMMARY_PATH.format(quote(task_id, safe="")),
            correlation_id=correlation_id,
            accepted_status_codes=frozenset({httpx.codes.OK, httpx.codes.NOT_FOUND}),
        )
        if response.status_code == httpx.codes.NOT_FOUND:
            self._caller.record_success()
            return None
        try:
            summary = _parse_summary(response.json()["data"])
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()
        return summary


def _parse_summary(data: Any) -> TaskSummary:
    if not isinstance(data, dict):
        raise TypeError("Resumo em formato invalido.")
    values = (data["id"], data["title"], data["createdById"], data["createdAt"])
    if not all(isinstance(value, str) for value in values):
        raise TypeError("Campo de texto em formato invalido.")
    source = data.get("source")
    conversation_id = None
    if source is not None:
        if not isinstance(source, dict) or not isinstance(source.get("conversationId"), str):
            raise TypeError("Origem em formato invalido.")
        conversation_id = source["conversationId"]
    created_at = datetime.fromisoformat(data["createdAt"])
    if created_at.tzinfo is None:
        raise ValueError("createdAt sem fuso.")
    return TaskSummary(
        id=data["id"],
        title=data["title"],
        created_by_id=data["createdById"],
        created_at=created_at,
        source_conversation_id=conversation_id,
    )
