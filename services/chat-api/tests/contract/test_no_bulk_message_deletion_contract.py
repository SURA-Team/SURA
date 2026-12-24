"""Sem exclusao em massa de mensagens (SPEC-031, T050; cenario 2.5, FR-006, DEC-007 q3).

A unica operacao `DELETE` sobre mensagens e a do `messageId`, sem corpo nem lista de
identificadores, no contrato e nas rotas do servico. Nao precisa de banco.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from sura_common.contract_testing import implemented_paths

from chat_api.main import create_app

CONTRACT = Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/chat.openapi.yaml"
PREFIX = "/api/v1"
MESSAGE_PATH = "/chat/conversations/{conversationId}/messages/{messageId}"
# SPEC-034: desafixar e desfavoritar tiram a marcacao de uma mensagem, sem excluir
# mensagem; `deleteMessageCategory` exclui a categoria, e as mensagens ficam.
# SPEC-030: a reacao da pessoa (`removeMessageReaction`) nao apaga mensagens.
SAVED_MARK_SUFFIXES = ("/pin", "/favorite", "/reaction")
SAVED_DELETES = {
    "unpinMessage",
    "unfavoriteMessage",
    "deleteMessageCategory",
    "removeMessageReaction",
}
# Tira a solicitacao so da caixa de quem recebe, sem apagar mensagens (SPEC-023, FR-004).
REQUEST_PATH = "/chat/conversation-requests/{conversationId}"


def _deletes(paths: dict[str, Any], prefix: str = "") -> dict[str, dict[str, Any]]:
    return {
        path.removeprefix(prefix): item["delete"]
        for path, item in paths.items()
        if "delete" in item
        and "/messages" in path
        and not path.endswith(SAVED_MARK_SUFFIXES)
    }


def test_o_contrato_so_exclui_uma_mensagem_por_pedido() -> None:
    paths = implemented_paths(yaml.safe_load(CONTRACT.read_text(encoding="utf-8")))

    deletes = _deletes(paths)

    assert list(deletes) == [MESSAGE_PATH]
    operation = deletes[MESSAGE_PATH]
    assert operation["operationId"] == "deleteMessage"
    assert "requestBody" not in operation
    # Os parametros sao so os do caminho: nenhum de consulta com lista de identificadores.
    path_parameters = paths[MESSAGE_PATH].get("parameters", [])
    assert all(p.get("in") != "query" for p in path_parameters + operation.get("parameters", []))
    # Nenhuma outra operacao do contrato recebe uma lista de mensagens para excluir. A
    # exclusao de uma solicitacao de conversa (`deleteConversationRequest`, SPEC-023) nao
    # apaga mensagens e fica fora da conferencia.
    for path, item in paths.items():
        for method, op in item.items():
            if method == "parameters" or op["operationId"] == "deleteConversationRequest":
                continue
            if op["operationId"] in SAVED_DELETES:
                continue
            assert "delete" not in op["operationId"].lower() or path in (
                MESSAGE_PATH,
                REQUEST_PATH,
            ), (path, method)


def test_o_servico_so_exclui_uma_mensagem_por_pedido() -> None:
    schema = create_app().openapi()

    deletes = _deletes(schema["paths"], PREFIX)

    assert list(deletes) == [MESSAGE_PATH]
    operation = deletes[MESSAGE_PATH]
    assert operation["operationId"] == "deleteMessage"
    assert "requestBody" not in operation
    assert {p["in"] for p in operation.get("parameters", [])} <= {"path", "header"}
