"""`pinMessage` e `unpinMessage` contra o Contrato OpenAPI de Chat (SPEC-034, T017).

Cenarios 1.1, 1.2, 1.3, 1.5, 1.6, 1.7 e 1.8, com o dono do canal manual (T024); ordem das
recusas 400, 404, 403, 409 (ADR-019, ADR-063 item 6). Em toda recusa nada e gravado. Rodam
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import (
    MANAGE,
    PUBLISH_GENERAL,
    assert_error,
    conversation,
    pin,
    pinned_ids,
    pinned_rows,
    send,
    unpin,
)
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

BASE_LIST = "/api/v1/chat/conversations"


def _group(chat_app: ChatTestApp, engine: Engine) -> tuple[str, list[str]]:
    """Grupo do `dono` com `u-2` e tres mensagens de `u-2`."""

    for user_id in ("dono", "u-2", "u-9"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2")
    ids = [send(chat_app, group_id, "u-2", body=f"Aviso {n}")["id"] for n in range(4)]
    return group_id, ids


def _items(response: Any) -> list[dict[str, Any]]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert_openapi_schema(body, "PinnedMessagesEnvelope")
    return body["data"]["items"]


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


def test_cenario_1_1_dono_do_grupo_fixa_e_recebe_a_lista(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    [item] = _items(pin(chat_app, group_id, ids[0], "dono", duration="sevenDays"))

    assert item["message"]["id"] == ids[0]
    assert item["duration"] == "sevenDays"
    assert "clientMessageId" not in item["message"]
    assert "viewerMarks" not in item["message"]
    pinned_at, expires_at = _instant(item["pinnedAt"]), _instant(item["expiresAt"])
    assert expires_at - pinned_at == timedelta(days=7)
    # Todos os participantes veem a fixada (cenario 1.1).
    assert pinned_ids(chat_app, group_id, "u-2") == [ids[0]]


def test_cenario_1_8_prazos_e_fixar_de_novo_troca_o_tempo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    [one_day] = _items(pin(chat_app, group_id, ids[0], "dono", duration="oneDay"))
    assert _instant(one_day["expiresAt"]) - _instant(one_day["pinnedAt"]) == timedelta(hours=24)

    [always] = _items(pin(chat_app, group_id, ids[0], "dono", duration="always"))

    assert always["duration"] == "always"
    assert "expiresAt" not in always
    assert _instant(always["pinnedAt"]) >= _instant(one_day["pinnedAt"])
    assert pinned_rows(clean_engine) == 1


def test_lista_da_fixada_mais_recente_para_a_mais_antiga(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    for message_id in ids[:3]:
        pin(chat_app, group_id, message_id, "dono")

    items = _items(pin(chat_app, group_id, ids[0], "dono"))

    # Fixar de novo poe a mensagem no topo (`pinnedAt` mais recente).
    assert [item["message"]["id"] for item in items] == [ids[0], ids[2], ids[1]]


def test_cenario_1_3_membro_do_grupo_recebe_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    assert_error(
        pin(chat_app, group_id, ids[0], "u-2"), 409, "CONVERSATION_ACTION_NOT_ALLOWED"
    )
    # A permissao de gerenciar canais nao vale no grupo.
    assert_error(
        pin(chat_app, group_id, ids[0], "u-2", MANAGE), 409, "CONVERSATION_ACTION_NOT_ALLOWED"
    )
    assert pinned_rows(clean_engine) == 0


def test_cenarios_1_2_e_1_3_canal_exige_a_permissao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    items = chat_app.client.get(BASE_LIST, headers=token("u-1")).json()["data"]["items"]
    general_id = next(item["id"] for item in items if item.get("channelKind") == "general")
    message_id = send(chat_app, general_id, "u-1", PUBLISH_GENERAL)["id"]

    error = assert_error(pin(chat_app, general_id, message_id, "u-1"), 403, "FORBIDDEN")

    assert error["details"]["requiredPermission"] == MANAGE
    assert pinned_rows(clean_engine) == 0
    assert conversation(chat_app, general_id, "u-1")["viewer"]["canPinMessages"] is False
    assert _items(pin(chat_app, general_id, message_id, "u-1", MANAGE))
    assert conversation(chat_app, general_id, "u-1", MANAGE)["viewer"]["canPinMessages"] is True


def test_canal_manual_o_dono_fixa_sem_a_permissao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    # ADR-063, item 4 (T024): no canal manual, o dono fixa e desafixa sem a permissao.
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    created = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "Gerentes", "participantIds": ["u-2"]},
        headers=token("dono", "chat.channels.create"),
    )
    assert created.status_code == 201, created.text
    channel_id = created.json()["data"]["id"]
    message_id = send(chat_app, channel_id, "dono")["id"]

    error = assert_error(pin(chat_app, channel_id, message_id, "u-2"), 403, "FORBIDDEN")
    assert error["details"]["requiredPermission"] == MANAGE
    assert conversation(chat_app, channel_id, "u-2")["viewer"]["canPinMessages"] is False
    assert pinned_rows(clean_engine) == 0

    assert conversation(chat_app, channel_id, "dono")["viewer"]["canPinMessages"] is True
    items = _items(pin(chat_app, channel_id, message_id, "dono"))
    assert [item["message"]["id"] for item in items] == [message_id]
    assert unpin(chat_app, channel_id, message_id, "dono").status_code == 204
    assert pinned_rows(clean_engine) == 0


def test_cenario_1_6_conversa_1_pra_1_os_dois_fixam(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    direct_id = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    ).json()["data"]["id"]
    first = send(chat_app, direct_id, "u-1")["id"]
    second = send(chat_app, direct_id, "u-2")["id"]

    _items(pin(chat_app, direct_id, first, "u-2"))
    items = _items(pin(chat_app, direct_id, second, "u-1"))

    assert {item["message"]["id"] for item in items} == {first, second}


def test_cenario_1_7_quarta_fixada_recebe_409_sem_mudar_nada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    for message_id in ids[:3]:
        _items(pin(chat_app, group_id, message_id, "dono"))

    assert_error(
        pin(chat_app, group_id, ids[3], "dono"), 409, "PINNED_MESSAGES_LIMIT_REACHED"
    )
    assert pinned_rows(clean_engine) == 3
    # Fixar de novo uma das tres nao ocupa vaga (N2).
    assert len(_items(pin(chat_app, group_id, ids[1], "dono", duration="always"))) == 3


def test_conversa_e_mensagem_inexistentes_recebem_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    other_group = create_group(clean_engine, "dono", "u-2", name="Outro")
    other_message = send(chat_app, other_group, "u-2")["id"]

    for response in (
        pin(chat_app, group_id, ids[0], "u-9"),
        pin(chat_app, str(uuid.uuid4()), ids[0], "dono"),
        unpin(chat_app, group_id, ids[0], "u-9"),
    ):
        assert_error(response, 404, "CONVERSATION_NOT_FOUND")
    for message_id in (str(uuid.uuid4()), "nao-e-uuid", other_message):
        assert_error(pin(chat_app, group_id, message_id, "dono"), 404, "MESSAGE_NOT_FOUND")
        assert_error(unpin(chat_app, group_id, message_id, "dono"), 404, "MESSAGE_NOT_FOUND")
    assert pinned_rows(clean_engine) == 0


def test_cenario_1_5_desafixar_responde_204_tambem_sem_fixacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    _items(pin(chat_app, group_id, ids[0], "dono"))

    assert_error(unpin(chat_app, group_id, ids[0], "u-2"), 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    first = unpin(chat_app, group_id, ids[0], "dono")
    again = unpin(chat_app, group_id, ids[0], "dono")

    for response in (first, again):
        assert response.status_code == 204
        assert response.content == b""
    assert pinned_ids(chat_app, group_id, "u-2") == []


@pytest.mark.parametrize(
    "payload",
    [{}, {"duration": "forever"}, {"duration": None}, {"duration": "oneDay", "extra": 1}],
    ids=["sem-duracao", "duracao-invalida", "nula", "campo-desconhecido"],
)
def test_corpo_invalido_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, payload: dict[str, Any]
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    response = chat_app.client.put(
        f"{BASE_LIST}/{group_id}/messages/{ids[0]}/pin", json=payload, headers=token("dono")
    )

    assert_error(response, 400, "VALIDATION_ERROR")
    assert pinned_rows(clean_engine) == 0

