"""Participantes do grupo: adicao, remocao, lista e historico (T059 e T062).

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
    for user_id in ("dono", *members, "u-novo", "u-outro"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": list(members)},
        headers=token("dono"),
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def _add(chat_app: ChatTestApp, group_id: str, user_id: str, body: dict[str, Any]) -> Any:
    return chat_app.client.post(f"{BASE}/{group_id}/participants", json=body, headers=token(user_id))


def _remove(chat_app: ChatTestApp, group_id: str, user_id: str, target: str) -> Any:
    return chat_app.client.delete(f"{BASE}/{group_id}/participants/{target}", headers=token(user_id))


def _participants(chat_app: ChatTestApp, group_id: str, user_id: str = "dono", **params: Any) -> Any:
    response = chat_app.client.get(
        f"{BASE}/{group_id}/participants", params=params, headers=token(user_id)
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _history(chat_app: ChatTestApp, group_id: str, user_id: str, **params: Any) -> Any:
    response = chat_app.client.get(
        f"{BASE}/{group_id}/history", params=params, headers=token(user_id)
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


# Adicao e remocao (T059)


def test_cenario_3_2_dono_adiciona_e_quem_ja_participa_e_ignorado(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")

    response = _add(chat_app, group_id, "dono", {"userIds": ["u-novo", "u-2"]})

    assert response.status_code == 204 and response.content == b""
    ids = [p["profile"]["id"] for p in _participants(chat_app, group_id)["items"]]
    assert ids == ["dono", "u-2", "u-novo"]
    added = [
        i["subject"]["id"]
        for i in _history(chat_app, group_id, "dono")["items"]
        if i["action"] == "participantAdded"
    ]
    # u-novo agora; u-2 so na criacao (DEC-027 q6), sem nova entrada ao ser ignorado.
    assert added == ["u-novo", "u-2"]


def test_adicionar_colega_inativo_responde_409_e_ninguem_entra(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    chat_app.users.put("u-9", "inactive")

    response = _add(chat_app, group_id, "dono", {"userIds": ["u-novo", "u-9"]})

    assert response.status_code == 409
    assert response.json()["error"]["details"] == {"unavailableUserIds": ["u-9"]}
    assert _participants(chat_app, group_id)["pagination"]["totalItems"] == 2


def test_cenario_3_3_dono_remove_e_o_removido_perde_o_acesso(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2", "u-3")

    assert _remove(chat_app, group_id, "dono", "u-3").status_code == 204

    # Perde a participacao e continua lendo ate a remocao (SPEC-026; ADR-042, item 6).
    participants = chat_app.client.get(f"{BASE}/{group_id}/participants", headers=token("u-3"))
    assert participants.status_code == 404
    assert participants.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
    detail = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-3"))
    assert detail.status_code == 200
    assert detail.json()["data"]["viewer"]["leftReason"] == "removed"
    listing = chat_app.client.get(BASE, headers=token("u-3")).json()["data"]["items"]
    [item] = [item for item in listing if item["id"] == group_id]
    assert item["viewer"]["canPublish"] is False and item["hasUnread"] is False
    [removed] = [
        i for i in _history(chat_app, group_id, "dono")["items"] if i["action"] == "participantRemoved"
    ]
    assert removed["actor"]["id"] == "dono" and removed["subject"]["id"] == "u-3"


def test_remover_quem_nao_participa_responde_204(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    assert _remove(chat_app, group_id, "dono", "u-outro").status_code == 204


def test_cenario_3_4_quem_nao_e_dono_recebe_409(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2", "u-3")

    for response in (
        _add(chat_app, group_id, "u-2", {"userIds": ["u-novo"]}),
        _remove(chat_app, group_id, "u-2", "u-3"),
    ):
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_can_publish_no_grupo_responde_400(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    response = _add(chat_app, group_id, "dono", {"userIds": ["u-novo"], "canPublish": True})
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "canPublish"


@pytest.mark.parametrize(
    ("actor", "target"),
    [("dono", "dono"), ("u-2", "dono"), ("u-2", "u-2")],
)
def test_remover_o_dono_ou_a_si_mesmo_responde_409(
    chat_app: ChatTestApp, actor: str, target: str
) -> None:
    group_id = _group(chat_app, "u-2")
    response = _remove(chat_app, group_id, actor, target)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"
    assert _participants(chat_app, group_id)["pagination"]["totalItems"] == 2


def test_quem_nao_participa_recebe_404(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    for response in (
        _add(chat_app, group_id, "u-outro", {"userIds": ["u-novo"]}),
        _remove(chat_app, group_id, "u-outro", "u-2"),
        chat_app.client.get(f"{BASE}/{group_id}/participants", headers=token("u-outro")),
        chat_app.client.get(f"{BASE}/{group_id}/history", headers=token("u-outro")),
    ):
        assert response.status_code == 404


def test_gerenciar_canal_automatico_ou_1_pra_1_responde_409(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active")
    chat_app.users.put("u-2", "active")
    general = chat_app.client.get(BASE, headers=token("u-1")).json()["data"]["items"][0]["id"]
    direct = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    ).json()["data"]["id"]

    for conversation_id in (general, direct):
        response = _add(chat_app, conversation_id, "u-1", {"userIds": ["u-2"]})
        assert response.status_code == 409


# Lista de participantes e historico (T062)


def test_participantes_dono_primeiro_e_paginados(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    _add(chat_app, group_id, "dono", {"userIds": ["u-novo"]})

    first = _participants(chat_app, group_id, page=1, pageSize=2)
    second = _participants(chat_app, group_id, page=2, pageSize=2)

    items = first["items"] + second["items"]
    assert items[0]["profile"]["id"] == "dono" and items[0]["role"] == "owner"
    assert [i["role"] for i in items[1:]] == ["member"] * 3
    assert items[-1]["profile"]["id"] == "u-novo"
    assert first["pagination"] == {"page": 1, "pageSize": 2, "totalItems": 4, "totalPages": 2}
    assert all(set(i) == {"profile", "role", "canPublish", "joinedAt"} for i in items)
    assert all(i["canPublish"] is True for i in items)


def test_historico_so_dentro_dos_periodos_de_quem_consulta(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    _add(chat_app, group_id, "dono", {"userIds": ["u-novo"]})

    # DEC-017 q3: quem entrou depois nao ve a criacao.
    late = [i["action"] for i in _history(chat_app, group_id, "u-novo")["items"]]
    early = [i["action"] for i in _history(chat_app, group_id, "u-2")["items"]]

    assert late == ["participantAdded"]
    # A adicao de u-novo, a entrada de u-2 na criacao (DEC-027 q6) e a criacao.
    assert early == ["participantAdded", "participantAdded", "conversationCreated"]


def test_historico_paginado_por_cursor(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    for user_id in ("u-novo", "u-outro"):
        _add(chat_app, group_id, "dono", {"userIds": [user_id]})

    first = _history(chat_app, group_id, "dono", limit=2)
    second = _history(chat_app, group_id, "dono", limit=2, cursor=first["nextCursor"])

    assert len(first["items"]) == 2 and first["nextCursor"]
    # A entrada de u-2 na criacao (DEC-027 q6) e a criacao.
    assert [i["action"] for i in second["items"]] == ["participantAdded", "conversationCreated"]
    assert second["nextCursor"] is None
    ids = [i["id"] for i in first["items"] + second["items"]]
    assert len(ids) == len(set(ids)) == 4


# Perfil restrito na adicao ao grupo (SPEC-023, T053).


def test_adicionar_pessoa_restrita_sem_a_permissao_responde_403(chat_app: ChatTestApp) -> None:
    group_id = _group(chat_app, "u-2")
    chat_app.users.put("rh", "active", chat_permissions=["chat.restrictedProfile.apply"])

    response = _add(chat_app, group_id, "dono", {"userIds": ["u-novo", "rh"]})

    assert response.status_code == 403
    assert response.json()["error"]["details"]["requiredPermission"] == (
        "chat.restrictedProfiles.contact"
    )
    ids = [item["profile"]["id"] for item in _participants(chat_app, group_id)["items"]]
    assert "u-novo" not in ids and "rh" not in ids
