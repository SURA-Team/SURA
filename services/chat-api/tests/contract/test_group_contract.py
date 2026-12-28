"""Contrato de `createGroup` (`POST /api/v1/chat/groups`; T058, cenario 3.1).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

pytestmark = requires_postgres

URL = "/api/v1/chat/groups"


def _seed(chat_app: ChatTestApp, *user_ids: str) -> None:
    for user_id in ("dono", *user_ids):
        chat_app.users.put(user_id, "active")


def _create(chat_app: ChatTestApp, body: dict[str, Any], user_id: str = "dono") -> Any:
    return chat_app.client.post(URL, json=body, headers=token(user_id))


def _ids(chat_app: ChatTestApp, user_id: str) -> list[str]:
    response = chat_app.client.get("/api/v1/chat/conversations", headers=token(user_id))
    return [item["id"] for item in response.json()["data"]["items"] if item["type"] == "group"]


def test_cenario_3_1_cria_o_grupo_com_quem_criou_como_dono(chat_app: ChatTestApp) -> None:
    _seed(chat_app, "u-2", "u-3", "u-4")

    response = _create(chat_app, {"name": "Turno da noite", "participantIds": ["u-2", "u-3", "u-4"]})

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["type"] == "group" and data["name"] == "Turno da noite"
    assert data["participantsCount"] == 4
    assert data["owner"]["id"] == "dono"
    assert data["viewer"].items() >= {
        "role": "owner",
        "canPublish": True,
        "canManageParticipants": True,
        "canLeave": True,
        "canModerateMessages": True,
        "canPinMessages": True,
    }.items()
    for user_id in ("dono", "u-2", "u-3", "u-4"):
        assert data["id"] in _ids(chat_app, user_id)


def test_quem_cria_na_lista_de_participantes_e_ignorado(chat_app: ChatTestApp) -> None:
    _seed(chat_app, "u-2")
    response = _create(chat_app, {"name": "Turno", "participantIds": ["dono", "u-2"]})
    assert response.status_code == 201
    assert response.json()["data"]["participantsCount"] == 2


def test_nome_com_espacos_nas_pontas_e_ajustado(chat_app: ChatTestApp) -> None:
    _seed(chat_app, "u-2")
    response = _create(chat_app, {"name": "  Turno  ", "participantIds": ["u-2"]})
    assert response.status_code == 201
    assert response.json()["data"]["name"] == "Turno"


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "", "participantIds": ["u-2"]}, "name"),
        ({"name": "   ", "participantIds": ["u-2"]}, "name"),
        ({"name": "x" * 81, "participantIds": ["u-2"]}, "name"),
        ({"name": "Turno", "participantIds": []}, "participantIds"),
        ({"name": "Turno", "participantIds": ["u-2", "u-2"]}, "participantIds"),
        ({"name": "Turno", "participantIds": [f"u-{i}" for i in range(101)]}, "participantIds"),
        ({"name": "Turno", "participantIds": ["dono"]}, "participantIds"),
        ({"name": "Turno"}, "participantIds"),
        ({"name": "Turno", "participantIds": ["u-2"], "extra": 1}, "extra"),
    ],
)
def test_entrada_invalida_responde_400(
    chat_app: ChatTestApp, body: dict[str, Any], field: str
) -> None:
    _seed(chat_app, "u-2")
    response = _create(chat_app, body)
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == field


def test_colega_inativo_responde_409_e_nada_e_criado(chat_app: ChatTestApp) -> None:
    _seed(chat_app, "u-2")
    chat_app.users.put("u-9", "inactive")

    response = _create(chat_app, {"name": "Turno", "participantIds": ["u-2", "u-9", "u-8"]})

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "CONVERSATION_USER_UNAVAILABLE"
    assert error["details"] == {"unavailableUserIds": ["u-9", "u-8"]}
    with chat_app.session_factory() as session:
        groups = session.execute(text("SELECT count(*) FROM conversations WHERE type = 'group'"))
        assert groups.scalar() == 0


def test_quem_cria_sem_estar_ativo_responde_409(chat_app: ChatTestApp) -> None:
    chat_app.users.put("dono", "inactive")
    chat_app.users.put("u-2", "active")
    response = _create(chat_app, {"name": "Turno", "participantIds": ["u-2"]})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_caso_de_borda_nome_repetido_e_aceito(chat_app: ChatTestApp) -> None:
    _seed(chat_app, "u-2")
    first = _create(chat_app, {"name": "Turno", "participantIds": ["u-2"]}).json()["data"]
    second = _create(chat_app, {"name": "Turno", "participantIds": ["u-2"]}).json()["data"]
    assert first["id"] != second["id"]


def test_criacao_entra_no_historico_e_na_auditoria(chat_app: ChatTestApp) -> None:
    _seed(chat_app, "u-2", "u-3", "u-4")
    conversation_id = _create(
        chat_app, {"name": "Turno", "participantIds": ["u-2", "u-3", "u-4"]}
    ).json()["data"]["id"]

    history = chat_app.client.get(
        f"/api/v1/chat/conversations/{conversation_id}/history", headers=token("u-2")
    ).json()["data"]["items"]
    # DEC-027 q6 (CHAT 22.10): um `participantAdded` por participante inicial, no mesmo
    # instante e logo depois da criacao, para o app mostrar "Voce adicionou ...".
    assert [item["action"] for item in history] == ["participantAdded"] * 3 + [
        "conversationCreated"
    ]
    assert all(item["actor"]["id"] == "dono" for item in history)
    added = history[:3]
    assert sorted(item["subject"]["id"] for item in added) == ["u-2", "u-3", "u-4"]
    assert len({item["occurredAt"] for item in added}) == 1
    assert added[0]["occurredAt"] > history[3]["occurredAt"]

    [event] = [e for e in chat_app.audit.list_events() if e.action.value == "ConversationCreated"]
    assert event.resource_id == conversation_id and event.user_id == "dono"
    assert event.category.value == "registration_changes"


def test_usuarios_fora_do_ar_depois_de_gravar_nao_vira_503(chat_app: ChatTestApp) -> None:
    """O grupo criado e montado com a consulta feita antes de gravar (revisao do #159).

    Com 503 depois da gravacao, a nova tentativa criaria o grupo em dobro.
    """

    _seed(chat_app, "u-2")
    original = chat_app.users.lookup

    def consultar_e_cair(ids, correlation_id):  # type: ignore[no-untyped-def]
        resposta = original(ids, correlation_id)
        chat_app.users.down = True
        return resposta

    chat_app.users.lookup = consultar_e_cair  # type: ignore[method-assign]

    response = _create(chat_app, {"name": "Turno", "participantIds": ["u-2"]})

    assert response.status_code == 201, response.text
    assert response.json()["data"]["owner"]["id"] == "dono"
    with chat_app.session_factory() as session:
        grupos = session.execute(
            text("SELECT count(*) FROM conversations WHERE type = 'group'")
        ).scalar_one()
    assert grupos == 1


# Perfil restrito na criacao do grupo (SPEC-023, T053; DEC-015 q4).


def test_grupo_com_pessoa_restrita_sem_a_permissao_responde_403_sem_criar(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app, "u-2")
    chat_app.users.put("rh", "active", chat_permissions=["chat.restrictedProfile.apply"])

    response = _create(chat_app, {"name": "Equipe", "participantIds": ["u-2", "rh"]})

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {
        "requiredPermission": "chat.restrictedProfiles.contact"
    }
    assert _ids(chat_app, "dono") == []
    allowed = chat_app.client.post(
        URL,
        json={"name": "Equipe", "participantIds": ["u-2", "rh"]},
        headers=token("dono", "chat.restrictedProfiles.contact"),
    )
    assert allowed.status_code == 201
