"""Cada rota do tasks-api confere com o contrato de Gerenciamento de Tarefas (SPEC-035, T025).

No modelo de `chat-api/tests/contract/test_contract_coverage.py`. Os valores esperados
ficam escritos no teste: uma mudanca no contrato ou nas rotas que nao seja feita nos dois
lados quebra este teste.

As operacoes ainda sem rota estao em `NOT_IMPLEMENTED` e sao esperadas de falhar
(`xfail` estrito): cada tarefa que criar a rota retira a operacao da lista. As cinco da
SPEC-036 (contrato 0.2.0) entraram na T002 dela, as tres da SPEC-038 (contrato 0.4.0),
na T019 e na T026 dela, e as duas da SPEC-039 (contrato 0.5.0), na T012 e na T027 dela.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tasks_api.main import API_PREFIX, create_app

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml"
)

# operationId -> (metodo, caminho, codigos de resposta)
EXPECTED = {
    "createTask": ("post", "/tasks", {"200", "201", "400", "401", "403", "503"}),
    "getTask": ("get", "/tasks/{taskId}", {"200", "400", "401", "403", "404", "503"}),
    "listAssigneeOptions": (
        "get",
        "/tasks/assignee-options",
        {"200", "400", "401", "403", "503"},
    ),
    # SPEC-036
    "listMyTasks": ("get", "/tasks", {"200", "400", "401", "403", "503"}),
    "updateTask": (
        "patch",
        "/tasks/{taskId}",
        {"200", "400", "401", "403", "404", "409", "412", "428", "503"},
    ),
    "deleteTask": (
        "delete",
        "/tasks/{taskId}",
        {"204", "400", "401", "403", "404", "409", "412", "428", "503"},
    ),
    "changeTaskStatus": (
        "put",
        "/tasks/{taskId}/status",
        {"200", "400", "401", "403", "404", "409", "412", "428", "503"},
    ),
    "returnTask": (
        "post",
        "/tasks/{taskId}/return",
        {"204", "400", "401", "403", "404", "409", "412", "428", "503"},
    ),
    # SPEC-038
    "getTeamAccess": ("get", "/tasks/team/access", {"200", "401", "403", "503"}),
    "getTeamPanel": ("get", "/tasks/team", {"200", "400", "401", "403", "503"}),
    "listTeamMemberTasks": (
        "get",
        "/tasks/team/members/{userId}/tasks",
        {"200", "400", "401", "403", "404", "503"},
    ),
    # SPEC-030: operacao interna, so para o Chat (contrato 0.3.0).
    "getTaskSummary": ("get", "/tasks/{taskId}/summary", {"200", "401", "403", "404", "503"}),
    # SPEC-039
    "searchTasks": ("get", "/tasks/search", {"200", "400", "401", "403", "503"}),
    "listSearchAssignees": (
        "get",
        "/tasks/search/assignees",
        {"200", "400", "401", "403", "503"},
    ),
}

# Vazio: as catorze operacoes do contrato 0.5.0 tem rota.
NOT_IMPLEMENTED: set[str] = set()


def _contract_operations() -> dict[str, tuple[str, str, set[str]]]:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    operations = {}
    for path, item in contract["paths"].items():
        for method, operation in item.items():
            if method == "parameters":
                continue
            operations[operation["operationId"]] = (method, path, set(operation["responses"]))
    return operations


def _app_operations() -> dict[str, tuple[str, str]]:
    schema = create_app().openapi()
    operations = {}
    for path, item in schema["paths"].items():
        for method, operation in item.items():
            if "operationId" in operation and path.startswith(API_PREFIX):
                operations[operation["operationId"]] = (method, path.removeprefix(API_PREFIX))
    return operations


def test_o_contrato_tem_exatamente_as_operacoes_esperadas() -> None:
    contract = _contract_operations()
    assert set(contract) == set(EXPECTED)
    for operation_id, (method, path, codes) in EXPECTED.items():
        assert contract[operation_id] == (method, path, codes), operation_id


@pytest.mark.parametrize(
    "operation_id",
    [
        pytest.param(
            operation_id,
            marks=pytest.mark.xfail(
                operation_id in NOT_IMPLEMENTED, reason="rota ainda nao criada", strict=True
            ),
        )
        for operation_id in EXPECTED
    ],
)
def test_cada_operacao_do_contrato_tem_rota_no_servico(operation_id: str) -> None:
    method, path, _ = EXPECTED[operation_id]

    assert _app_operations().get(operation_id) == (method, path)


def test_nenhuma_rota_fora_do_contrato() -> None:
    assert set(_app_operations()) <= set(EXPECTED)
