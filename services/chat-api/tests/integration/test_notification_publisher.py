"""Publicação dos avisos da mensagem nova (SPEC-028, T034; pesquisa R4 e R5; D4 e D5).

- a mensagem grava o aviso na mesma transação e o publica depois do commit (cenário 2.1);
- a falha da publicação não desfaz a mensagem, e a rotina repete;
- acima de 500 destinatários, o evento é dividido; o autor não recebe; o canal geral
  leva o nome fixo;
- a conversa silenciada não publica até o prazo vencer (cenários 3.2 e 3.5);
- o evento gravado não tem o texto da mensagem (SC-002 e SC-003);
- a repetição do mesmo envio não grava outro aviso.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_notifications import CONVERSATIONS, expire_mute, mute, send
from chat_realtime import add_active_member, add_member, create_group
from sqlalchemy import Engine, text

from chat_api.api.dependencies import (
    build_notification_outbox_dispatcher,
    get_notification_publishing,
)
from chat_api.infrastructure.database.models import GENERAL_CHANNEL_ID
from chat_api.jobs.publish_notifications import run_pass

pytestmark = requires_postgres

SECRET_BODY = "Texto sigiloso da mensagem 42"


@pytest.fixture
def app(chat_app: ChatTestApp) -> ChatTestApp:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    return chat_app


def _outbox(engine: Engine) -> list[dict[str, Any]]:
    with engine.connect() as connection:
        return [
            dict(row._mapping)
            for row in connection.execute(
                text(
                    "SELECT event_key, event, attempts, last_error FROM notification_outbox"
                    " ORDER BY event_key"
                )
            )
        ]


def _published(app: ChatTestApp) -> list[dict[str, Any]]:
    return [event.to_payload() for event in app.notifications.published]


def test_mensagem_publica_o_aviso_depois_do_commit(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3", name="Recepção")

    message = send(app, conversation_id, "u-1", SECRET_BODY)

    [event] = _published(app)
    assert event["eventKey"] == f"{message['id']}:chat.message:1"
    assert event["type"] == "chat.message"
    assert event["itemId"] == conversation_id
    assert event["actorId"] == "u-1"
    assert event["params"] == {"conversationType": "group", "conversationName": "Recepção"}
    # O autor não recebe; cada um com as próprias não lidas.
    assert event["recipients"] == [
        {"userId": "u-2", "pendingCount": 1},
        {"userId": "u-3", "pendingCount": 1},
    ]
    # Aceito: o pedido sai da tabela.
    assert _outbox(clean_engine) == []

    send(app, conversation_id, "u-1", "outra")
    assert app.notifications.published[-1].recipients[0].pending_count == 2


def test_evento_nao_tem_o_texto_da_mensagem(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2", name="Recepção")
    app.notifications.down = True

    send(app, conversation_id, "u-1", SECRET_BODY)

    [row] = _outbox(clean_engine)
    assert SECRET_BODY not in str(row["event"])
    assert set(row["event"]) <= {
        "eventKey", "type", "occurredAt", "recipients", "itemId", "actorId", "groupKey",
        "params",
    }


def test_falha_nao_desfaz_a_mensagem_e_a_rotina_repete(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    app.notifications.down = True

    message = send(app, conversation_id, "u-1")

    # A mensagem foi gravada e o pedido ficou, com a tentativa e o código do erro.
    listed = app.client.get(
        f"{CONVERSATIONS}/{conversation_id}/messages", headers=token("u-2")
    ).json()["data"]["items"]
    assert [m["id"] for m in listed] == [message["id"]]
    [row] = _outbox(clean_engine)
    assert (row["attempts"], row["last_error"]) == (1, "network_error")

    # A rotina repete quando o pedido vence.
    with clean_engine.begin() as connection:
        connection.execute(text("UPDATE notification_outbox SET next_attempt_at = now()"))
    app.notifications.down = False
    dispatcher = build_notification_outbox_dispatcher(
        app.session_factory, app.client.app.dependency_overrides[get_notification_publishing]()  # type: ignore[attr-defined]
    )
    report = run_pass(dispatcher)

    assert report.published == [f"{message['id']}:chat.message:1"]
    assert _outbox(clean_engine) == []


def test_repeticao_do_envio_nao_grava_outro_aviso(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    body = {"clientMessageId": str(uuid.uuid4()), "body": "oi"}
    path = f"{CONVERSATIONS}/{conversation_id}/messages"

    assert app.client.post(path, json=body, headers=token("u-1")).status_code == 201
    assert app.client.post(path, json=body, headers=token("u-1")).status_code == 200

    assert len(app.notifications.published) == 1


def test_silenciada_nao_publica_ate_vencer(app: ChatTestApp, clean_engine: Engine) -> None:
    # Cenários 3.2 e 3.5.
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    assert mute(app, conversation_id, "u-2").status_code == 200

    send(app, conversation_id, "u-1")
    [event] = _published(app)
    assert [r["userId"] for r in event["recipients"]] == ["u-3"]

    expire_mute(clean_engine, conversation_id, "u-2")
    send(app, conversation_id, "u-1")
    assert [r.user_id for r in app.notifications.published[-1].recipients] == ["u-2", "u-3"]


def test_todos_silenciados_nao_publica_nada(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    assert mute(app, conversation_id, "u-2", "always").status_code == 200

    send(app, conversation_id, "u-1")

    assert app.notifications.calls == 0
    assert _outbox(clean_engine) == []


def test_mais_de_500_destinatarios_dividem_o_evento(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    members = [f"m-{n:04d}" for n in range(520)]
    conversation_id = create_group(clean_engine, "u-1", *members)

    message = send(app, conversation_id, "u-1")

    # Os dois eventos saem com o mesmo horario, e o desempate e um id aleatorio: a ordem
    # de publicacao nao e garantida.
    events = sorted(_published(app), key=lambda e: e["eventKey"])
    assert [e["eventKey"] for e in events] == [
        f"{message['id']}:chat.message:1",
        f"{message['id']}:chat.message:2",
    ]
    assert [len(e["recipients"]) for e in events] == [500, 20]
    everyone = [r["userId"] for e in events for r in e["recipients"]]
    assert sorted(everyone) == members


def test_canal_geral_leva_o_nome_fixo(app: ChatTestApp, clean_engine: Engine) -> None:
    for user_id in ("u-1", "u-2"):
        add_active_member(clean_engine, user_id)
        add_member(clean_engine, str(GENERAL_CHANNEL_ID), user_id)

    send_headers = token("u-1", "chat.generalChannel.publish")
    response = app.client.post(
        f"{CONVERSATIONS}/{GENERAL_CHANNEL_ID}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "oi"},
        headers=send_headers,
    )
    assert response.status_code == 201, response.text

    [event] = _published(app)
    assert event["params"] == {
        "conversationType": "channel",
        "conversationName": "Rede Andrade — Geral",
    }
    assert [r["userId"] for r in event["recipients"]] == ["u-2"]
