"""Recusas de `sendMessage` (SPEC-024, T048; cenarios 2.1 a 2.4; pesquisa R11).

Ordem das respostas: 401, 404, 403 e 409, como na SPEC-022. Em toda recusa nada e
gravado: o aviso `pg_notify` vai na transacao da gravacao, e sem gravacao nao ha evento.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from sqlalchemy import Engine, text

from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.participation import LeftReason

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"
PUBLISH_GENERAL = "chat.generalChannel.publish"


def _send(chat_app: ChatTestApp, conversation_id: str, headers: dict[str, str]) -> Any:
    return chat_app.client.post(
        f"{BASE}/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "oi"},
        headers=headers,
    )


def _assert_error(response: Any, status: int, code: str) -> dict[str, Any]:
    assert response.status_code == status, response.text
    error = response.json()["error"]
    assert error["code"] == code
    return error


def _messages(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM messages")).scalar_one()


def _conversation_ids(chat_app: ChatTestApp, user_id: str) -> dict[str, str]:
    """Lista as conversas, o que tambem poe o colaborador nos canais automaticos."""

    items = chat_app.client.get(BASE, headers=token(user_id)).json()["data"]["items"]
    return {item.get("channelKind") or item["type"]: item["id"] for item in items}


def test_cenario_2_1_quem_nao_participa_recebe_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-9"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "u-1", "u-2")

    _assert_error(_send(chat_app, group_id, token("u-9")), 404, "CONVERSATION_NOT_FOUND")
    _assert_error(
        _send(chat_app, str(uuid.uuid4()), token("u-1")), 404, "CONVERSATION_NOT_FOUND"
    )
    assert _messages(clean_engine) == 0


def test_cenario_2_2_canal_geral_exige_a_permissao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    general_id = _conversation_ids(chat_app, "u-1")["general"]

    error = _assert_error(_send(chat_app, general_id, token("u-1")), 403, "FORBIDDEN")

    assert error["details"]["requiredPermission"] == PUBLISH_GENERAL
    assert _messages(clean_engine) == 0
    assert _send(chat_app, general_id, token("u-1", PUBLISH_GENERAL)).status_code == 201


def test_cenario_2_3_removido_e_quem_saiu_recebem_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    with unit_of_work(clean_engine)() as repos:
        repos.conversations.close_participation(
            group_id, "u-2", now(), LeftReason.REMOVED, removed_by="u-1"
        )
        repos.conversations.close_participation(group_id, "u-3", now(), LeftReason.LEFT)

    for user_id in ("u-2", "u-3"):
        _assert_error(_send(chat_app, group_id, token(user_id)), 404, "CONVERSATION_NOT_FOUND")
    assert _messages(clean_engine) == 0


def test_cenario_2_4_inativado_com_sessao_revogada_recebe_401(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "u-1", "u-2")

    # A inativacao revoga as sessoes (ADR-005): a Auth API recusa o token.
    response = _send(chat_app, group_id, {"Authorization": "Bearer recusado"})

    _assert_error(response, 401, "AUTH_ACCESS_TOKEN_FAILED")
    assert _messages(clean_engine) == 0


def test_cenario_2_4_inativo_no_chat_com_token_aceito_recebe_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    direct_id = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    ).json()["data"]["id"]
    # A conversa 1 pra 1 continua depois da inativacao (DEC-007 q2).
    with unit_of_work(clean_engine)() as repos:
        repos.members.save("u-1", MemberState(MemberStatus.INACTIVE, None, now()), now())

    response = _send(chat_app, direct_id, token("u-1"))

    _assert_error(response, 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    assert _messages(clean_engine) == 0


def test_canal_da_propriedade_inativa_fica_so_leitura(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1", "active", "prop-1")
    chat_app.structure.put_property("prop-1", "active")
    property_id = _conversation_ids(chat_app, "u-1")["property"]
    assert _send(chat_app, property_id, token("u-1")).status_code == 201

    chat_app.structure.put_property("prop-1", "inactive")
    response = _send(chat_app, property_id, token("u-1"))

    _assert_error(response, 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    assert _messages(clean_engine) == 1


def test_canal_manual_so_o_dono_e_os_liberados_publicam(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id)
    channel_id = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "Avisos", "participantIds": ["u-2", "u-3"], "publisherIds": ["u-3"]},
        headers=token("dono", "chat.channels.create"),
    ).json()["data"]["id"]

    refused = _send(chat_app, channel_id, token("u-2"))

    _assert_error(refused, 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    assert _messages(clean_engine) == 0
    assert _send(chat_app, channel_id, token("dono")).status_code == 201
    assert _send(chat_app, channel_id, token("u-3")).status_code == 201


# Perfil restrito no envio (SPEC-023, T037; cenarios 2.2 e 4.3).


def test_colega_que_passou_a_restrito_recebe_403_com_a_permissao_exigida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    direct_id = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    ).json()["data"]["id"]
    # O perfil de u-2 passa a ser restrito depois da conversa aberta.
    chat_app.users.put("u-2", chat_permissions=["chat.restrictedProfile.apply"])

    response = _send(chat_app, direct_id, token("u-1"))

    error = _assert_error(response, 403, "FORBIDDEN")
    assert error["details"] == {"requiredPermission": "chat.restrictedProfiles.contact"}
    assert _messages(clean_engine) == 0
    allowed = _send(chat_app, direct_id, token("u-1", "chat.restrictedProfiles.contact"))
    assert allowed.status_code == 201
