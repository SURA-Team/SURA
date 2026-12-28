"""Nenhuma operacao devolve versao anterior da mensagem (SPEC-031, T025; cenario 1.2;
DEC-004 q3; ADR-059, item 6).

- Pelo contrato e pelas rotas (sem banco): nenhum esquema do Contrato OpenAPI de Chat nem
  do Contrato WebSocket do Chat tem campo de versao ou de texto anterior, e nenhuma rota
  do contrato ou do servico le versoes.
- Pela resposta (PostgreSQL, depois da T037 e da T038): depois de uma edicao,
  `listConversationMessages`, `getConversation` e `listConversations` trazem so o texto
  novo.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

import yaml
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import MESSAGES, edit, requires_edit_core, send
from chat_realtime import create_group
from contract_schemas import ASYNCAPI_PATH, OPENAPI_PATH
from sqlalchemy import Engine

from chat_api.main import create_app

BASE = "/api/v1/chat/conversations"
# Marcacoes da mensagem da SPEC-034 (fixar, favoritar e categorizar): nao leem versoes.
SAVED_MARKS = ("pin", "favorite", "categories")
# SPEC-030: reacao, quem reagiu, thread e a referencia da origem de tarefa, sem texto antigo.
SPEC030_RESOURCES = ("reaction", "reactions", "thread", "reference")
# SPEC-029: o acesso ao conteudo de um anexo da mensagem, nao a versao dela.
SPEC029_RESOURCES = ("attachments/{attachmentId}/url",)
# Nomes que indicariam versao anterior, historico de texto ou texto original.
FORBIDDEN_FIELD = re.compile(
    r"version|previous|original|history.*body|body.*history|oldBody|edits$", re.IGNORECASE
)


def _properties(node: Any, path: str = "") -> Iterator[tuple[str, str]]:
    """Todos os nomes de campo declarados em `properties`, com o caminho no arquivo."""

    if isinstance(node, dict):
        properties = node.get("properties")
        if isinstance(properties, dict):
            for name in properties:
                yield path, name
        for key, value in node.items():
            yield from _properties(value, f"{path}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _properties(value, f"{path}/{index}")


def _load(path: Any) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_nenhum_esquema_dos_contratos_tem_campo_de_versao_anterior() -> None:
    for contract in (OPENAPI_PATH, ASYNCAPI_PATH):
        found = [
            f"{where}: {name}"
            for where, name in _properties(_load(contract))
            if FORBIDDEN_FIELD.search(name)
        ]
        assert found == [], (contract.name, found)


def test_nenhuma_rota_do_contrato_nem_do_servico_le_versoes() -> None:
    contract_paths = list(_load(OPENAPI_PATH)["paths"])
    app_paths = list(create_app().openapi()["paths"])

    for path in contract_paths + app_paths:
        assert "version" not in path.lower(), path
    # Sobre a mensagem, so o recurso dela (`editMessage` e `deleteMessage`), as marcacoes
    # da SPEC-034 (`/pin`, `/favorite` e `/categories`) e as informacoes de entrega e
    # leitura (`getMessageInfo`, SPEC-025), sem sub-recurso como `/versions` ou `/history`.
    message_path = "/chat/conversations/{conversationId}/messages/{messageId}"
    message_resources = [p for p in contract_paths if "{messageId}" in p]
    assert sorted(message_resources) == sorted(
        [message_path, f"{message_path}/info"]
        + [f"{message_path}/{mark}" for mark in SAVED_MARKS + SPEC030_RESOURCES + SPEC029_RESOURCES]
    )


def test_a_mensagem_do_contrato_so_tem_o_texto_atual() -> None:
    schemas = _load(OPENAPI_PATH)["components"]["schemas"]

    for name in ("Message", "MessagePreview", "EditMessageInput"):
        bodies = [p for p in schemas[name]["properties"] if "body" in p.lower()]
        assert bodies == ["body"], (name, bodies)


@requires_postgres
@requires_edit_core
def test_cenario_1_2_depois_da_edicao_as_leituras_trazem_so_o_texto_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    old = "Texto antigo 7f3a"
    sent = send(chat_app, conversation_id, token("u-1"), old)
    assert edit(chat_app, conversation_id, sent["id"], "u-1", "Texto novo").status_code == 200

    for user_id in ("u-1", "u-2"):
        listed = chat_app.client.get(MESSAGES.format(conversation_id), headers=token(user_id))
        detail = chat_app.client.get(f"{BASE}/{conversation_id}", headers=token(user_id))
        summary = chat_app.client.get(BASE, headers=token(user_id))

        for response in (listed, detail, summary):
            assert response.status_code == 200, response.text
            assert old not in response.text
        [message] = listed.json()["data"]["items"]
        assert (message["body"], "editedAt" in message) == ("Texto novo", True)
        preview = next(
            item["lastMessage"]
            for item in summary.json()["data"]["items"]
            if item["id"] == conversation_id
        )
        assert preview["body"] == "Texto novo"
