"""Nenhum dado sensivel nos logs do chat-api (SPEC-024, T067; constituicao, principio IV).

Percorre o caminho das mensagens e do tempo real com valores marcados: pedido do ticket,
conexao, `ping`, envio, evento, repeticao com outro texto (409), texto acima do limite
(400), ticket repetido (recusado) e leitura das mensagens. Depois procura nos registros de
log capturados o texto das mensagens, o ticket, a `url` da conexao e o access token. Os
registros sao capturados em `Logger.callHandlers`, antes dos handlers: assim entram tambem
os loggers proprios do chat-api, que nao propagam ao raiz (`json_stdout_logger`).

O log do uvicorn com a query do WebSocket nao passa pelo cliente de teste: o filtro que
troca o ticket por `***` e conferido aqui com o registro no formato do uvicorn, e a
conferencia dos logs do Compose fica na descricao do PR. Rodam com `CHAT_TEST_POSTGRES_URL`.

A SPEC-034 (T073) estende a busca as operacoes das fixadas, das favoritas e das
categorias, com o evento `conversation.pinnedMessagesUpdated`: nenhum nome de categoria
(nem o recusado por repetido ou longo demais) e nenhum texto de mensagem nos logs
(pesquisa da SPEC-034, R12).

A edicao, a exclusao e a remocao pela moderacao (SPEC-031, T074; FR-005, SC-002; ADR-063)
tem teste proprio: o texto antigo e o novo nao aparecem nos logs capturados nem nos eventos
de auditoria, nem na remocao aceita nem na recusada (403).
"""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

import pytest
from chat_app import ChatTestApp, jwt_token
from chat_database import requires_postgres
from chat_edit import backdate, delete, edit, requires_edit_core, send
from chat_pins import conversation, pin, unpin
from chat_pins import send as send_as
from chat_realtime import (
    TICKETS,
    add_active_member,
    connect,
    create_group,
    realtime_path,
    receive_json_within,
)
from chat_saved import (
    category_messages,
    conversation_messages,
    create_category,
    delete_category,
    favorite,
    list_categories,
    list_favorites,
    new_category,
    rename_category,
    set_categories,
    unfavorite,
)
from sqlalchemy import Engine
from starlette.testclient import WebSocketDisconnect

from chat_api.domain.audit import AuditAction
from chat_api.infrastructure.audit.structured_log_audit_trail import (
    build_audit_log_record,
)
from chat_api.infrastructure.realtime.realtime_log import (
    UVICORN_ERROR_LOGGER_NAME,
    WEBSOCKET_LOG_PREFIX,
    install_websocket_log_filter,
)

pytestmark = requires_postgres

MESSAGES = "/api/v1/chat/conversations/{}/messages"


@pytest.fixture
def captured_logs(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[str]]:
    """Cada registro de log, formatado com a excecao, de qualquer logger."""

    lines: list[str] = []
    formatter = logging.Formatter("%(name)s %(levelname)s %(message)s")
    original = logging.Logger.callHandlers

    def capture(self: logging.Logger, record: logging.LogRecord) -> None:
        lines.append(formatter.format(record))
        original(self, record)

    monkeypatch.setattr(logging.Logger, "callHandlers", capture)
    # O `fileConfig` do `alembic/env.py`, rodado pela migracao do banco de teste na mesma
    # sessao, desliga os loggers que ja existiam; em producao, a migracao roda em outro
    # processo (`chat-api-init`). Todos voltam a registrar durante o teste.
    disabled = [
        logger
        for logger in logging.Logger.manager.loggerDict.values()
        if isinstance(logger, logging.Logger) and logger.disabled
    ]
    for logger in disabled:
        logger.disabled = False
    # Tudo a partir de DEBUG, para nada escapar por causa do nivel.
    previous = logging.root.level
    logging.root.setLevel(logging.DEBUG)
    yield lines
    logging.root.setLevel(previous)
    for logger in disabled:
        logger.disabled = True


def _assert_absent(lines: list[str], secrets: dict[str, str]) -> None:
    text = "\n".join(lines)
    found = [name for name, value in secrets.items() if value and value in text]
    assert not found, f"Valores sensiveis no log: {', '.join(found)}"


def test_caminho_das_mensagens_e_do_tempo_real_nao_registra_dados_sensiveis(
    realtime_app: ChatTestApp, clean_engine: Engine, captured_logs: list[str]
) -> None:
    app = realtime_app
    add_active_member(clean_engine, "u-1")
    conversation_id = create_group(clean_engine, "u-1", name="Recepcao")

    access_token = jwt_token("u-1", session_id=f"sessao-{uuid.uuid4()}")
    headers = {"Authorization": f"Bearer {access_token}"}
    body = f"Texto sigiloso {uuid.uuid4()}"
    other_body = f"Outro texto sigiloso {uuid.uuid4()}"
    too_long = f"Longo sigiloso {uuid.uuid4()} " + "x" * 4_000
    client_id = str(uuid.uuid4())

    ticket_response = app.client.post(TICKETS, headers=headers)
    assert ticket_response.status_code == 201, ticket_response.text
    url = ticket_response.json()["data"]["url"]
    ticket = parse_qs(urlsplit(url).query)["ticket"][0]

    with app.client.websocket_connect(realtime_path(url)) as websocket:
        websocket.send_json({"action": "ping"})
        assert receive_json_within(websocket) == {"type": "pong"}

        sent = app.client.post(
            MESSAGES.format(conversation_id),
            json={"clientMessageId": client_id, "body": body},
            headers=headers,
        )
        assert sent.status_code == 201, sent.text
        event = receive_json_within(websocket)
        assert event["data"]["message"]["body"] == body

    conflict = app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": client_id, "body": other_body},
        headers=headers,
    )
    assert conflict.status_code == 409
    invalid = app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": str(uuid.uuid4()), "body": too_long},
        headers=headers,
    )
    assert invalid.status_code == 400
    # O mesmo ticket na segunda conexao e recusado (uso unico).
    with (
        pytest.raises(WebSocketDisconnect),
        app.client.websocket_connect(realtime_path(url)) as reused,
    ):
        receive_json_within(reused)
    listed = app.client.get(MESSAGES.format(conversation_id), headers=headers)
    assert listed.status_code == 200

    # A captura funciona: os registros da conexao aberta e da recusada estao la.
    text = "\n".join(captured_logs)
    assert "chat_realtime_connection_opened" in text
    assert "chat_realtime_connection_refused" in text
    _assert_absent(
        captured_logs,
        {
            "texto da mensagem": body,
            "texto da repeticao": other_body,
            "texto acima do limite": too_long[:40],
            "ticket": ticket,
            "url da conexao": url,
            "access token": access_token,
            "claims do access token": access_token.split(".")[1],
        },
    )


@requires_edit_core
def test_edicao_e_exclusao_nao_registram_o_texto_antigo_nem_o_novo(
    realtime_app: ChatTestApp, clean_engine: Engine, captured_logs: list[str]
) -> None:
    app = realtime_app
    add_active_member(clean_engine, "u-1")
    add_active_member(clean_engine, "u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2", name="Recepcao")
    access_token = jwt_token("u-1", session_id=f"sessao-{uuid.uuid4()}")
    headers = {"Authorization": f"Bearer {access_token}"}

    original = f"Original sigiloso {uuid.uuid4()}"
    edited_body = f"Editado sigiloso {uuid.uuid4()}"
    too_long = f"Edicao longa sigilosa {uuid.uuid4()} " + "x" * 4_000
    late_body = f"Edicao fora do prazo sigilosa {uuid.uuid4()}"
    after_delete = f"Edicao da excluida sigilosa {uuid.uuid4()}"
    old_original = f"Antiga sigilosa {uuid.uuid4()}"
    moderated = f"Removida pela moderacao sigilosa {uuid.uuid4()}"
    member_token = jwt_token("u-2", session_id=f"sessao-{uuid.uuid4()}")
    member_headers = {"Authorization": f"Bearer {member_token}"}

    ticket_response = app.client.post(TICKETS, headers=headers)
    assert ticket_response.status_code == 201, ticket_response.text
    url = ticket_response.json()["data"]["url"]

    with app.client.websocket_connect(realtime_path(url)) as websocket:
        sent = send(app, conversation_id, headers, original)
        assert receive_json_within(websocket)["type"] == "message.created"

        # Edicao aceita, repetida sem mudanca (nada gravado) e recusada pelo tamanho.
        response = edit(app, conversation_id, sent["id"], headers, edited_body)
        assert response.status_code == 200, response.text
        event = receive_json_within(websocket)
        assert event["type"] == "message.updated"
        assert event["data"]["message"]["body"] == edited_body
        assert (
            edit(app, conversation_id, sent["id"], headers, edited_body).status_code
            == 200
        )
        assert (
            edit(app, conversation_id, sent["id"], headers, too_long).status_code == 400
        )

        # Exclusao aceita, com o aviso sem o texto.
        response = delete(app, conversation_id, sent["id"], headers)
        assert response.status_code == 200, response.text
        event = receive_json_within(websocket)
        assert event["type"] == "message.updated"
        assert (
            "body" not in event["data"]["message"]
            or not event["data"]["message"]["body"]
        )

    # Edicao da excluida (404) e edicao fora do prazo (409).
    assert (
        edit(app, conversation_id, sent["id"], headers, after_delete).status_code == 404
    )
    old = send(app, conversation_id, headers, old_original)
    backdate(clean_engine, old["id"], 3_600)
    assert edit(app, conversation_id, old["id"], headers, late_body).status_code == 409
    assert delete(app, conversation_id, old["id"], headers).status_code == 409

    # Remocao pela moderacao (ADR-063): o participante comum e recusado (403) na mensagem
    # do dono, e o dono remove a do participante dias depois do envio.
    assert delete(app, conversation_id, old["id"], member_headers).status_code == 403
    removed = send(app, conversation_id, member_headers, moderated)
    backdate(clean_engine, removed["id"], 3 * 24 * 3_600)
    response = delete(app, conversation_id, removed["id"], headers)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["deletion"]["by"] == "moderation"

    # A captura funciona e a auditoria registrou a edicao e a exclusao, so o fato.
    assert "chat_realtime_connection_opened" in "\n".join(captured_logs)
    actions = [event.action for event in app.audit.list_events()]
    assert AuditAction.CHAT_MESSAGE_EDITED in actions
    assert AuditAction.CHAT_MESSAGE_DELETED in actions
    assert AuditAction.CHAT_MESSAGE_REMOVED_BY_MODERATION in actions
    audit_lines = [
        json.dumps(build_audit_log_record(event, "test"), default=str) + repr(event)
        for event in app.audit.list_events()
    ]
    secrets = {
        "texto original": original,
        "texto editado": edited_body,
        "edicao acima do limite": too_long[:40],
        "edicao fora do prazo": late_body,
        "edicao da excluida": after_delete,
        "texto da mensagem antiga": old_original,
        "texto removido pela moderacao": moderated,
    }
    _assert_absent(captured_logs, secrets)
    _assert_absent(audit_lines, secrets)


def test_linha_do_uvicorn_com_o_websocket_sai_sem_o_ticket(
    captured_logs: list[str],
) -> None:
    install_websocket_log_filter()
    ticket = f"ticket-{uuid.uuid4()}"
    logger = logging.getLogger(UVICORN_ERROR_LOGGER_NAME)
    # O uvicorn deixa este logger em INFO ao subir; aqui o nivel e posto a mao.
    previous = logger.level
    logger.setLevel(logging.INFO)
    try:
        logger.info(
            WEBSOCKET_LOG_PREFIX + " [accepted]",
            "127.0.0.1:50000",
            f"/api/v1/chat/realtime?ticket={ticket}",
        )
    finally:
        logger.setLevel(previous)

    assert any("/api/v1/chat/realtime?ticket=***" in line for line in captured_logs)
    _assert_absent(captured_logs, {"ticket": ticket})


def test_fixadas_favoritas_e_categorias_nao_registram_nome_nem_texto(
    realtime_app: ChatTestApp, clean_engine: Engine, captured_logs: list[str]
) -> None:
    """SPEC-034, T073: as onze operacoes, o `getConversation` e o evento das fixadas."""

    app = realtime_app
    for user_id in ("dono", "u-2"):
        app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    body = f"Texto sigiloso {uuid.uuid4()}"
    message_id = send_as(app, group_id, "u-2", body=body)["id"]

    marker = uuid.uuid4().hex[:12]
    category_name = f"Categoria {marker}"
    renamed = f"Renomeada {marker}"
    too_long = f"Longa {marker} " + "y" * 40

    with connect(app, "u-2") as member:
        assert pin(app, group_id, message_id, "dono").status_code == 200
        assert (
            receive_json_within(member)["data"]["pinnedMessages"][0]["message"]["body"]
            == body
        )
        assert conversation(app, group_id, "u-2")["pinnedMessages"]
        assert unpin(app, group_id, message_id, "dono").status_code == 204
        assert receive_json_within(member)["data"]["pinnedMessages"] == []

    assert favorite(app, group_id, message_id, "u-2").status_code == 204
    assert list_favorites(app, "u-2").status_code == 200
    category_id = new_category(app, "u-2", category_name)
    assert create_category(app, "u-2", category_name).status_code == 409
    assert create_category(app, "u-2", too_long).status_code == 400
    assert rename_category(app, "u-2", category_id, renamed).status_code == 200
    assert (
        set_categories(app, group_id, message_id, "u-2", [category_id]).status_code
        == 204
    )
    assert list_categories(app, "u-2").status_code == 200
    assert category_messages(app, "u-2", category_id).status_code == 200
    assert conversation_messages(app, group_id, "u-2").status_code == 200
    assert delete_category(app, "u-2", category_id).status_code == 204
    assert unfavorite(app, group_id, message_id, "u-2").status_code == 204

    # A captura funciona: os registros de cada grupo de operacoes estao la.
    text = "\n".join(captured_logs)
    for event_type in (
        "chat_pinned_messages",
        "chat_saved_message",
        "chat_message_category",
        "chat_realtime_fanout",
    ):
        assert event_type in text, event_type
    _assert_absent(
        captured_logs,
        {
            "texto da mensagem": body,
            "nome da categoria": category_name,
            "nome renomeado": renamed,
            "nome acima do limite": too_long,
            "marca dos nomes": marker,
        },
    )
