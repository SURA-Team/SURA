"""Contrato de `leaveConversation` no grupo (T060; cenarios 3.5 e 3.6, FR-010b).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def _group(chat_app: ChatTestApp, *members: str) -> str:
    for user_id in ("dono", *members, "u-fora"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": list(members)},
        headers=token("dono"),
    )
    return response.json()["data"]["id"]


def _leave(chat_app: ChatTestApp, group_id: str, user_id: str, body: Any = None) -> Any:
    kwargs: dict[str, Any] = {"headers": token(user_id)}
    if body is not None:
        kwargs["json"] = body
    return chat_app.client.post(f"{BASE}/{group_id}/leave", **kwargs)


def _history(chat_app: ChatTestApp, group_id: str, user_id: str) -> list[dict[str, Any]]:
    response = chat_app.client.get(f"{BASE}/{group_id}/history", headers=token(user_id))
    return response.json()["data"]["items"]


def _owner(chat_app: ChatTestApp, group_id: str, user_id: str) -> str:
    response = chat_app.client.get(f"{BASE}/{group_id}", headers=token(user_id))
    return response.json()["data"]["owner"]["id"]


def test_cenario_3_5_participante_sai_e_os_demais_veem_no_historico(
    chat_app: ChatTestApp,
) -> None:
    group_id = _group(chat_app, "u-2", "u-3")

    assert _leave(chat_app, group_id, "u-3").status_code == 204

    [left] = [i for i in _history(chat_app, group_id, "u-2") if i["action"] == "participantLeft"]
    assert left["subject"]["id"] == "u-3"
    # Quem saiu continua lendo, so para leitura (SPEC-026; ADR-042, item 6).
    detail = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-3"))
    assert detail.status_code == 200
    assert detail.json()["data"]["viewer"]["leftReason"] == "left"
    assert detail.json()["data"]["viewer"]["canPublish"] is False


@pytest.mark.parametrize("body", [None, {}, {"newOwnerId": "u-fora"}, {"newOwnerId": "dono"}])
def test_cenario_3_6_dono_sem_sucessor_valido_recebe_409(chat_app: ChatTestApp, body: Any) -> None:
    group_id = _group(chat_app, "u-2", "u-3")

    response = _leave(chat_app, group_id, "dono", body)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_OWNER_SUCCESSOR_REQUIRED"
    assert _owner(chat_app, group_id, "dono") == "dono"


def test_cenario_3_6_dono_com_sucessor_valido_sai(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2", "u-3")

    response = _leave(chat_app, group_id, "dono", {"newOwnerId": "u-3"})

    assert response.status_code == 204
    assert _owner(chat_app, group_id, "u-2") == "u-3"
    viewer = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-3")).json()["data"]["viewer"]
    assert viewer["role"] == "owner" and viewer["canManageParticipants"] is True
    [changed] = [i for i in _history(chat_app, group_id, "u-2") if i["action"] == "ownerChanged"]
    assert changed["subject"]["id"] == "u-3" and changed["reason"] == "ownerLeft"


def test_caso_de_borda_ultimo_participante_sai_e_o_grupo_fica_so_para_leitura(
    chat_app: ChatTestApp,
) -> None:
    group_id = _group(chat_app, "u-2")
    _leave(chat_app, group_id, "u-2")

    assert _leave(chat_app, group_id, "dono").status_code == 204

    # Pela DEC-086 q1 (SPEC-026), o grupo continua na lista de quem saiu, so para leitura.
    for user_id in ("dono", "u-2"):
        items = chat_app.client.get(BASE, headers=token(user_id)).json()["data"]["items"]
        [item] = [item for item in items if item["id"] == group_id]
        assert item["viewer"]["leftReason"] == "left"
        assert item["viewer"]["canPublish"] is False


def test_sair_de_canal_automatico_ou_1_pra_1_responde_409(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active")
    chat_app.users.put("u-2", "active")
    general = chat_app.client.get(BASE, headers=token("u-1")).json()["data"]["items"][0]["id"]
    direct = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    ).json()["data"]["id"]

    for conversation_id in (general, direct):
        response = _leave(chat_app, conversation_id, "u-1")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_quem_nao_participa_recebe_404(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    assert _leave(chat_app, group_id, "u-fora").status_code == 404


def test_saida_entra_na_auditoria(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    _leave(chat_app, group_id, "dono", {"newOwnerId": "u-2"})
    actions = [e.action.value for e in chat_app.audit.list_events()]
    assert "ConversationParticipantLeft" in actions and "ConversationOwnerChanged" in actions


# Saida nos canais (T070, historia 4)


def _manual_channel(chat_app: ChatTestApp) -> str:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "Gerentes", "participantIds": ["u-2", "u-3"]},
        headers=token("dono", "chat.channels.create"),
    )
    return response.json()["data"]["id"]


def test_cenario_4_4_participante_sai_do_canal_manual(chat_app: ChatTestApp) -> None:
    channel_id = _manual_channel(chat_app)
    assert _leave(chat_app, channel_id, "u-3").status_code == 204
    # Quem saiu le o canal ate a saida, sem os participantes (SPEC-026).
    detail = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-3"))
    assert detail.json()["data"]["viewer"]["leftReason"] == "left"
    participants = chat_app.client.get(f"{BASE}/{channel_id}/participants", headers=token("u-3"))
    assert participants.status_code == 404


def test_cenario_4_5_nao_ha_saida_dos_canais_automaticos(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active", "p-1")
    items = chat_app.client.get(BASE, headers=token("u-1")).json()["data"]["items"]
    automatic = [i for i in items if i.get("channelKind") in ("general", "property")]
    assert len(automatic) == 2

    for item in automatic:
        assert item["viewer"]["canLeave"] is False
        response = _leave(chat_app, item["id"], "u-1")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_cenario_4_6_dono_do_canal_manual_precisa_de_sucessor(chat_app: ChatTestApp) -> None:
    channel_id = _manual_channel(chat_app)

    refused = _leave(chat_app, channel_id, "dono")
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "CONVERSATION_OWNER_SUCCESSOR_REQUIRED"

    assert _leave(chat_app, channel_id, "dono", {"newOwnerId": "u-3"}).status_code == 204
    viewer = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-3")).json()["data"]["viewer"]
    assert viewer["role"] == "owner" and viewer["canPublish"] is True


def test_cenario_4_6_inativacao_do_dono_do_canal_manual(chat_app: ChatTestApp) -> None:
    channel_id = _manual_channel(chat_app)

    response = chat_app.client.put(
        "/api/v1/chat/members/dono",
        json={"status": "inactive", "propertyId": None, "effectiveAt": "2099-01-01T00:00:00Z"},
    )

    assert response.status_code == 204
    detail = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-2")).json()["data"]
    assert detail["owner"]["id"] in ("u-2", "u-3")
    new_owner = detail["owner"]["id"]
    viewer = chat_app.client.get(f"{BASE}/{channel_id}", headers=token(new_owner)).json()["data"]["viewer"]
    assert viewer["canPublish"] is True and viewer["canManageParticipants"] is True
