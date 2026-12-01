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
    assert chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-3")).status_code == 404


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


def test_caso_de_borda_ultimo_participante_sai_e_o_grupo_some(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    _leave(chat_app, group_id, "u-2")

    assert _leave(chat_app, group_id, "dono").status_code == 204

    for user_id in ("dono", "u-2"):
        items = chat_app.client.get(BASE, headers=token(user_id)).json()["data"]["items"]
        assert group_id not in [item["id"] for item in items]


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
