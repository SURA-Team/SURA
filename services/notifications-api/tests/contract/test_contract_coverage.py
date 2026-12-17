"""Cada rota do notifications-api confere com o contrato de Notificacoes (SPEC-040, T026).

No modelo de `tasks-api/tests/contract/test_contract_coverage.py`. Os valores esperados
ficam escritos no teste: uma mudanca no contrato ou nas rotas que nao seja feita nos dois
lados quebra este teste.

As operacoes ainda sem rota estao em `NOT_IMPLEMENTED` e sao esperadas de falhar
(`xfail` estrito): cada tarefa que criar a rota retira a operacao da lista (T046, para o
aparelho, e T069, para a central, que deixa o teste todo verde no fim da historia 2).
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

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

NOT_IMPLEMENTED: set[str] = {
    "listNotifications",
    "getNotificationUnreadSummary",
    "listUnreadNotificationItems",
    "markNotificationsAsRead",
    "markAllNotificationsAsRead",
    "registerPushDevice",
    "removePushDevice",
}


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


def test_nenhuma_rota_para_desligar_tipos_de_aviso() -> None:
    # FR-018: nao ha preferencia de avisos. Conferido de novo na T111.
    for _, path in _app_operations().values():
        assert "preference" not in path and "settings" not in path
