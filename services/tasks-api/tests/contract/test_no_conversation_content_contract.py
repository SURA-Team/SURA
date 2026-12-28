"""Nenhum campo de `Task` traz conteudo de conversa (T068; SC-004 e D9).

A tarefa criada a partir do Chat guarda so a referencia a mensagem. A lista de campos e
fechada no contrato (`additionalProperties: false`) e no schema de resposta do app.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from sura_common.contract_testing import assert_matches_contract

from tasks_api.api.schemas import Task, TaskSourceOutput

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml"
)
TASK_FIELDS = {
    "id",
    "title",
    "description",
    "status",
    "reminder",
    "returned",
    "returnInfo",
    "createdById",
    "assigneeId",
    "createdBy",
    "assignee",
    "dueDate",
    "dueTime",
    "overdue",
    "source",
    "createdAt",
    "completedAt",
    "version",
}
SOURCE_FIELDS = {"type", "conversationId", "messageId"}


def _schemas() -> dict:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["components"]["schemas"]


def test_task_do_contrato_so_tem_os_campos_da_tarefa() -> None:
    schemas = _schemas()

    for name, fields in (("Task", TASK_FIELDS), ("TaskSource", SOURCE_FIELDS)):
        assert_matches_contract(fields, schemas[name]["properties"], schemas[name], name)
        assert schemas[name]["additionalProperties"] is False


def test_resposta_do_app_so_tem_os_campos_da_tarefa() -> None:
    assert set(Task.model_fields) == TASK_FIELDS
    assert set(TaskSourceOutput.model_fields) == SOURCE_FIELDS
