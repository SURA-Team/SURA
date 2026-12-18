"""Historico funcional e auditoria lado a lado (T085; ADR-008, ADR-029, pesquisa R11).

Cada criacao, adicao, remocao, saida e liberacao gera um item em `conversation_history` e
um evento de "Alteracoes de cadastro"; as entradas e saidas automaticas dos canais geral
e da propriedade geram so o item do historico.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

pytestmark = requires_postgres

BASE = "/api/v1/chat"


def _history_actions(chat_app: ChatTestApp) -> list[str]:
    with chat_app.session_factory() as session:
        return list(
            session.execute(
                text("SELECT action FROM conversation_history ORDER BY occurred_at, action")
            ).scalars()
        )


def _audit_actions(chat_app: ChatTestApp) -> list[str]:
    return [
        event.action.value
        for event in chat_app.audit.list_events()
        if event.category.value == "registration_changes"
    ]


def test_mudancas_manuais_vao_ao_historico_e_a_auditoria(chat_app: ChatTestApp) -> None:
    for user_id in ("dono", "u-2", "u-3", "u-4"):
        chat_app.users.put(user_id, "active")
    owner = token("dono", "chat.channels.create")
    client = chat_app.client

    channel_id = client.post(
        f"{BASE}/channels", json={"name": "C", "participantIds": ["u-2", "u-3"]}, headers=owner
    ).json()["data"]["id"]
    client.post(f"{BASE}/conversations/{channel_id}/participants", json={"userIds": ["u-4"]},
                headers=owner)
    client.patch(f"{BASE}/conversations/{channel_id}/participants/u-2",
                 json={"canPublish": True}, headers=owner)
    client.patch(f"{BASE}/conversations/{channel_id}/participants/u-2",
                 json={"canPublish": False}, headers=owner)
    client.delete(f"{BASE}/conversations/{channel_id}/participants/u-3", headers=owner)
    client.post(f"{BASE}/conversations/{channel_id}/leave", json={"newOwnerId": "u-4"},
                headers=owner)

    expected_history = [
        "conversationCreated",
        # u-2 e u-3 na criacao (DEC-027 q6) e u-4 depois.
        "participantAdded",
        "participantAdded",
        "participantAdded",
        "publisherGranted",
        "publisherRevoked",
        "participantRemoved",
        "ownerChanged",
        "participantLeft",
    ]
    assert sorted(_history_actions(chat_app)) == sorted(expected_history)
    assert sorted(_audit_actions(chat_app)) == sorted(
        [
            "ConversationCreated",
            "ConversationParticipantAdded",
            "ConversationPublisherGranted",
            "ConversationPublisherRevoked",
            "ConversationParticipantRemoved",
            "ConversationOwnerChanged",
            "ConversationParticipantLeft",
        ]
    )
    for event in chat_app.audit.list_events():
        assert event.resource_id == channel_id and event.user_id == "dono"


def test_entradas_e_saidas_automaticas_so_vao_ao_historico(chat_app: ChatTestApp) -> None:
    client = chat_app.client
    sync = "/api/v1/chat/members/u-1"
    client.put(sync, json={"status": "active", "propertyId": "p-1",
                           "effectiveAt": "2026-12-01T10:00:00Z"})
    client.put(sync, json={"status": "active", "propertyId": "p-2",
                           "effectiveAt": "2026-12-01T11:00:00Z"})
    client.put(sync, json={"status": "inactive", "propertyId": None,
                           "effectiveAt": "2026-12-01T12:00:00Z"})

    actions = _history_actions(chat_app)
    assert set(actions) == {"participantJoined", "participantDeparted"}
    assert len(actions) == 6
    assert _audit_actions(chat_app) == []


# Acesso negado pelo perfil restrito (SPEC-023, T039).


def test_403_do_perfil_restrito_grava_o_acesso_negado(chat_app: ChatTestApp) -> None:
    chat_app.users.put("a")
    chat_app.users.put("rh", chat_permissions=["chat.restrictedProfile.apply"])

    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "rh"}, headers=token("a")
    )

    assert response.status_code == 403
    [event] = [
        event
        for event in chat_app.audit.list_events()
        if event.category.value == "security"
    ]
    assert event.success is False
    assert event.user_id == "a"
    assert event.metadata["requiredPermission"] == "chat.restrictedProfiles.contact"
