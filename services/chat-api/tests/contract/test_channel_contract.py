"""Canais manuais: criacao e publicacao (T068 e T069; historia 4, DEC-003 q4).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres

pytestmark = requires_postgres

CREATE = "chat.channels.create"
CONTACT = "chat.restrictedProfiles.contact"
MANAGE = "chat.channels.manage"
BASE = "/api/v1/chat/conversations"


def _channel(chat_app: ChatTestApp, publishers: list[str] | None = None) -> str:
    for user_id in ("dono", "u-2", "u-3", "u-gestor", "u-novo"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/channels",
        json={
            "name": "Gerentes",
            "participantIds": ["u-2", "u-3", "u-gestor"],
            "publisherIds": publishers or [],
        },
        headers=token("dono", CREATE),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _viewer(chat_app: ChatTestApp, channel_id: str, user_id: str, *perms: str) -> dict[str, Any]:
    response = chat_app.client.get(f"{BASE}/{channel_id}", headers=token(user_id, *perms))
    assert response.status_code == 200
    return response.json()["data"]["viewer"]


def _patch(chat_app: ChatTestApp, channel_id: str, actor: str, target: str, value: bool,
           *perms: str) -> Any:
    return chat_app.client.patch(
        f"{BASE}/{channel_id}/participants/{target}",
        json={"canPublish": value},
        headers=token(actor, *perms),
    )


# Criacao (T068)


def test_cenario_4_1_cria_o_canal_com_a_permissao(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)

    detail = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("dono")).json()["data"]
    assert detail["type"] == "channel" and detail["channelKind"] == "manual"
    assert detail["name"] == "Gerentes" and detail["owner"]["id"] == "dono"
    for user_id in ("u-2", "u-3"):
        items = chat_app.client.get(BASE, headers=token(user_id)).json()["data"]["items"]
        assert channel_id in [item["id"] for item in items]
    assert chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-novo")).status_code == 404


def test_criacao_do_canal_registra_quem_entrou(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)

    history = chat_app.client.get(
        f"{BASE}/{channel_id}/history", headers=token("u-2")
    ).json()["data"]["items"]
    # DEC-027 q6: um `participantAdded` por participante inicial, logo depois da criacao.
    assert [item["action"] for item in history] == ["participantAdded"] * 3 + [
        "conversationCreated"
    ]
    assert sorted(item["subject"]["id"] for item in history[:3]) == ["u-2", "u-3", "u-gestor"]
    assert all(item["actor"]["id"] == "dono" for item in history)


def test_cenario_4_2_sem_a_permissao_recebe_403(chat_app: ChatTestApp) -> None:
    chat_app.users.put("dono", "active")
    chat_app.users.put("u-2", "active")

    response = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "Gerentes", "participantIds": ["u-2"]},
        headers=token("dono"),
    )

    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": CREATE}


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "C", "participantIds": ["u-2"], "publisherIds": ["u-3"]}, "publisherIds"),
        ({"name": "C", "participantIds": ["u-2"], "publisherIds": ["u-2", "u-2"]}, "publisherIds"),
        ({"name": " ", "participantIds": ["u-2"]}, "name"),
        ({"name": "C", "participantIds": []}, "participantIds"),
    ],
)
def test_entrada_invalida_responde_400(
    chat_app: ChatTestApp, body: dict[str, Any], field: str
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/channels", json=body, headers=token("dono", CREATE)
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == field


# Perfil restrito no canal manual (SPEC-023, T078; cenarios 4.7 e 4.8; ADR-064).


def test_canal_com_pessoa_restrita_exige_a_permissao_de_contato(chat_app: ChatTestApp) -> None:
    chat_app.users.put("dono", "active")
    chat_app.users.put("rh", "active", chat_permissions=["chat.restrictedProfile.apply"])
    body = {"name": "Avisos", "participantIds": ["rh"]}

    def create(*permissions: str) -> Any:
        return chat_app.client.post(
            "/api/v1/chat/channels", json=body, headers=token("dono", *permissions)
        )

    # Sem `chat.channels.create`, essa recusa vem antes.
    assert create(CONTACT).json()["error"]["details"] == {"requiredPermission": CREATE}
    refused = create(CREATE)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "FORBIDDEN"
    assert refused.json()["error"]["details"] == {"requiredPermission": CONTACT}
    assert create(CREATE, CONTACT).status_code == 201


def test_colega_inativo_no_canal_responde_409(chat_app: ChatTestApp) -> None:
    chat_app.users.put("dono", "active")
    chat_app.users.put("u-9", "inactive")
    response = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "C", "participantIds": ["u-9"]},
        headers=token("dono", CREATE),
    )
    assert response.status_code == 409
    assert response.json()["error"]["details"] == {"unavailableUserIds": ["u-9"]}


# Publicacao (T069)


def test_cenario_4_3_dono_e_liberados_publicam_os_demais_nao(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app, publishers=["u-2"])

    assert _viewer(chat_app, channel_id, "dono")["canPublish"] is True
    assert _viewer(chat_app, channel_id, "u-2")["canPublish"] is True
    assert _viewer(chat_app, channel_id, "u-3")["canPublish"] is False
    # A permissao do canal geral nao vale no canal manual.
    assert _viewer(chat_app, channel_id, "u-3", "chat.generalChannel.publish")["canPublish"] is False

    participants = chat_app.client.get(
        f"{BASE}/{channel_id}/participants", headers=token("u-3")
    ).json()["data"]["items"]
    by_id = {p["profile"]["id"]: p["canPublish"] for p in participants}
    assert by_id == {"dono": True, "u-2": True, "u-3": False, "u-gestor": False}


def test_dono_libera_e_retira_a_publicacao(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)

    assert _patch(chat_app, channel_id, "dono", "u-3", True).status_code == 204
    assert _viewer(chat_app, channel_id, "u-3")["canPublish"] is True
    # Repetir nao muda nada.
    assert _patch(chat_app, channel_id, "dono", "u-3", True).status_code == 204
    assert _patch(chat_app, channel_id, "dono", "u-3", False).status_code == 204
    assert _viewer(chat_app, channel_id, "u-3")["canPublish"] is False

    history = chat_app.client.get(f"{BASE}/{channel_id}/history", headers=token("dono"))
    actions = [i["action"] for i in history.json()["data"]["items"]]
    assert actions[:2] == ["publisherRevoked", "publisherGranted"]
    events = [e.action.value for e in chat_app.audit.list_events()]
    assert "ConversationPublisherGranted" in events and "ConversationPublisherRevoked" in events


def test_quem_nao_e_dono_sem_gerenciar_recebe_403(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)

    for response in (
        _patch(chat_app, channel_id, "u-2", "u-3", True),
        chat_app.client.post(
            f"{BASE}/{channel_id}/participants", json={"userIds": ["u-novo"]}, headers=token("u-2")
        ),
        chat_app.client.delete(f"{BASE}/{channel_id}/participants/u-3", headers=token("u-2")),
    ):
        assert response.status_code == 403
        assert response.json()["error"]["details"] == {"requiredPermission": MANAGE}


def test_com_chat_channels_manage_gerencia_qualquer_canal_manual(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)

    assert _patch(chat_app, channel_id, "u-gestor", "u-3", True, MANAGE).status_code == 204
    added = chat_app.client.post(
        f"{BASE}/{channel_id}/participants",
        json={"userIds": ["u-novo"], "canPublish": True},
        headers=token("u-gestor", MANAGE),
    )
    assert added.status_code == 204
    assert _viewer(chat_app, channel_id, "u-novo")["canPublish"] is True
    removed = chat_app.client.delete(
        f"{BASE}/{channel_id}/participants/u-2", headers=token("u-gestor", MANAGE)
    )
    assert removed.status_code == 204
    assert _viewer(chat_app, channel_id, "u-gestor", MANAGE)["canManageParticipants"] is True


def test_publicacao_do_dono_ou_fora_do_canal_manual_responde_409(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id, "active")
    group_id = chat_app.client.post(
        "/api/v1/chat/groups", json={"name": "G", "participantIds": ["u-2"]}, headers=token("dono")
    ).json()["data"]["id"]

    for response in (
        _patch(chat_app, channel_id, "dono", "dono", False),
        _patch(chat_app, group_id, "dono", "u-2", True),
    ):
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_publicacao_de_quem_nao_participa_responde_409(chat_app: ChatTestApp) -> None:
    channel_id = _channel(chat_app)
    response = _patch(chat_app, channel_id, "dono", "u-novo", True)
    assert response.status_code == 409
    assert response.json()["error"]["details"] == {"unavailableUserIds": ["u-novo"]}
