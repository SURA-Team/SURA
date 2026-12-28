"""Conversas que ja existiam e a autorizacao de continuacao (SPEC-023, T055; cenarios 4.3
a 4.6; pesquisa R8). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres

pytestmark = requires_postgres

BASE = "/api/v1/chat"
RESTRICTED = "chat.restrictedProfile.apply"
CONTACT = "chat.restrictedProfiles.contact"


def _open(chat_app: ChatTestApp, headers: dict[str, str], colleague: str) -> str:
    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": colleague}, headers=headers
    )
    assert response.status_code in (200, 201), response.text
    return response.json()["data"]["id"]


def _send(chat_app: ChatTestApp, conversation_id: str, headers: dict[str, str]) -> Any:
    return chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "Oi!"},
        headers=headers,
    )


def _viewer(chat_app: ChatTestApp, conversation_id: str, headers: dict[str, str]) -> dict:
    response = chat_app.client.get(f"{BASE}/conversations/{conversation_id}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]["viewer"]


def _old_conversation(chat_app: ChatTestApp) -> str:
    """A e B conversam; depois, o perfil de B passa a ser restrito."""

    chat_app.users.put("a", name="Ana")
    chat_app.users.put("b", name="Bia")
    conversation_id = _open(chat_app, token("a"), "b")
    assert _send(chat_app, conversation_id, token("a")).status_code == 201
    assert _send(chat_app, conversation_id, token("b")).status_code == 201
    chat_app.users.put("b", name="Bia", chat_permissions=[RESTRICTED])
    return conversation_id


def test_cenario_4_3_a_ve_o_historico_mas_nao_envia(chat_app: ChatTestApp) -> None:
    conversation_id = _old_conversation(chat_app)

    history = chat_app.client.get(
        f"{BASE}/conversations/{conversation_id}/messages", headers=token("a")
    )
    response = _send(chat_app, conversation_id, token("a"))

    assert len(history.json()["data"]["items"]) == 2
    assert response.status_code == 403
    viewer = _viewer(chat_app, conversation_id, token("a"))
    assert viewer["canPublish"] is False
    assert viewer["publishRestriction"] == "restrictedCounterpart"


def test_can_authorize_continuation_so_para_a_restrita(chat_app: ChatTestApp) -> None:
    conversation_id = _old_conversation(chat_app)

    assert _viewer(chat_app, conversation_id, token("b", RESTRICTED))[
        "canAuthorizeContinuation"
    ] is True
    assert "canAuthorizeContinuation" not in _viewer(chat_app, conversation_id, token("a"))

    # O outro lado passa a ter a permissao: nao ha o que autorizar.
    chat_app.users.put("a", name="Ana", chat_permissions=[CONTACT])
    assert "canAuthorizeContinuation" not in _viewer(
        chat_app, conversation_id, token("b", RESTRICTED)
    )


def test_cenario_4_4_b_autoriza_e_a_volta_a_enviar(chat_app: ChatTestApp) -> None:
    conversation_id = _old_conversation(chat_app)

    authorized = chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/continuation", headers=token("b", RESTRICTED)
    )

    assert authorized.status_code == 204
    assert _send(chat_app, conversation_id, token("a")).status_code == 201
    assert "canAuthorizeContinuation" not in _viewer(
        chat_app, conversation_id, token("b", RESTRICTED)
    )


def test_cenario_4_5_b_escreve_e_a_volta_a_enviar(chat_app: ChatTestApp) -> None:
    conversation_id = _old_conversation(chat_app)

    assert _send(chat_app, conversation_id, token("b", RESTRICTED)).status_code == 201

    assert _send(chat_app, conversation_id, token("a")).status_code == 201


def test_cenario_4_6_aceite_da_restrita_vale_mesmo_sem_a_permissao_depois(
    chat_app: ChatTestApp,
) -> None:
    chat_app.users.put("lider", name="Lia", chat_permissions=[CONTACT])
    chat_app.users.put("rh", name="Rita", chat_permissions=[RESTRICTED])
    conversation_id = _open(chat_app, token("lider", CONTACT), "rh")
    assert _send(chat_app, conversation_id, token("lider", CONTACT)).status_code == 201
    accepted = chat_app.client.post(
        f"{BASE}/conversation-requests/{conversation_id}/accept", headers=token("rh", RESTRICTED)
    )
    assert accepted.status_code == 204

    # A permissao sai do perfil de quem enviou; a conversa aceita continua aberta.
    assert _send(chat_app, conversation_id, token("lider")).status_code == 201


def test_b_deixa_de_ser_restrita_e_a_volta_a_enviar(chat_app: ChatTestApp) -> None:
    conversation_id = _old_conversation(chat_app)
    assert _send(chat_app, conversation_id, token("a")).status_code == 403

    chat_app.users.put("b", name="Bia")

    assert _send(chat_app, conversation_id, token("a")).status_code == 201
