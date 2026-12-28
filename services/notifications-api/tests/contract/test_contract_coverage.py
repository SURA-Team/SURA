"""Cada rota do notifications-api confere com o contrato de Notificacoes (SPEC-040, T026).

No modelo de `tasks-api/tests/contract/test_contract_coverage.py`. Os valores esperados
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

from notifications_api.main import API_PREFIX, create_app

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/notificacoes.openapi.yaml"
)

_PUBLIC = {"200", "400", "401", "403", "503"}
# operationId -> (metodo, caminho, codigos de resposta)
EXPECTED = {
    "listNotifications": ("get", "/notifications", _PUBLIC),
    "getNotificationUnreadSummary": (
        "get",
        "/notifications/unread-summary",
        {"200", "401", "403", "503"},
    ),
    "listUnreadNotificationItems": ("get", "/notifications/unread-items", _PUBLIC),
    "markNotificationsAsRead": ("post", "/notifications/read", _PUBLIC),
    "markAllNotificationsAsRead": ("post", "/notifications/read-all", {"200", "401", "403", "503"}),
    "registerPushDevice": ("put", "/notifications/push-device", {"204", "400", "401", "403", "503"}),
    "removePushDevice": (
        "post",
        "/notifications/push-device/remove",
        {"204", "400", "401", "403", "503"},
    ),
    "publishNotifications": ("post", "/notifications/events", {"202", "400", "401", "403", "503"}),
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


def test_nenhuma_rota_para_desligar_tipos_de_aviso() -> None:
    # FR-018: nao ha preferencia de avisos. Conferido de novo na T111.
    for _, path in _app_operations().values():
        assert "preference" not in path and "settings" not in path
