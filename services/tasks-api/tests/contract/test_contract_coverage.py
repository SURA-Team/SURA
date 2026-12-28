"""Cada rota do tasks-api confere com o contrato de Gerenciamento de Tarefas (SPEC-035, T025).

No modelo de `chat-api/tests/contract/test_contract_coverage.py`. Os valores esperados
ficam escritos no teste: uma mudanca no contrato ou nas rotas que nao seja feita
nos dois lados quebra este teste. A excecao e o contrato que chega antes do codigo, com a
marca `x-sura-status` (`sura_common.contract_testing`).
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from sura_common.contract_testing import (
    assert_matches_contract,
    implemented_paths,
    planned_operations,
)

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


def _contract_operations() -> dict[str, tuple[str, str, set[str], dict]]:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    operations = {}
    for path, item in implemented_paths(contract).items():
        for method, operation in item.items():
            if method == "parameters":
                continue
            operations[operation["operationId"]] = (
                method,
                path,
                set(operation["responses"]),
                operation,
            )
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
    assert set(contract) == set(EXPECTED), "rota sem codigo: x-sura-status: APROVADO_NAO_IMPLEMENTADO"
    for operation_id, (method, path, codes) in EXPECTED.items():
        *address, declared, operation = contract[operation_id]
        assert address == [method, path], operation_id
        assert_matches_contract(codes, declared, operation, operation_id)


def test_operacao_marcada_como_nao_implementada_nao_tem_rota() -> None:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    ready = planned_operations(contract) & set(_app_operations())
    assert not ready, f"rota pronta: mude a marca no contrato para IMPLEMENTADO: {ready}"


@pytest.mark.parametrize("operation_id", EXPECTED)
def test_cada_operacao_do_contrato_tem_rota_no_servico(operation_id: str) -> None:
    method, path, _ = EXPECTED[operation_id]

    assert _app_operations().get(operation_id) == (method, path)


def test_nenhuma_rota_fora_do_contrato() -> None:
    assert set(_app_operations()) <= set(EXPECTED)
