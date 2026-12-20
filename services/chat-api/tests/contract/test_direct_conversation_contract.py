"""Contrato de `openDirectConversation` (`POST /api/v1/chat/direct-conversations`; T048).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

pytestmark = requires_postgres

URL = "/api/v1/chat/direct-conversations"
DETAIL_KEYS = {
    "id", "type", "channelKind", "name", "counterpart", "property", "readOnly",
    "lastActivityAt", "viewer", "createdAt", "participantsCount", "owner",
    # SPEC-024: ultima mensagem, ultimo `seq` e marca de nao lida.
    "lastMessage", "lastSeq", "hasUnread",
    # SPEC-034: fixadas da conversa.
    "pinnedMessages",
    # SPEC-028: contador de nao lidas e silencio.
    "unreadCount", "mute",
}
VIEWER_KEYS = {
    "role", "canPublish", "canManageParticipants", "canLeave", "canModerateMessages",
    # SPEC-023: estado da solicitacao e perfil restrito.
    "requestStatus", "publishRestriction", "canAuthorizeContinuation",
    # SPEC-026: entrada no periodo e ultimo `seq` visto.
    "joinedAt", "lastReadSeq",
    # SPEC-034: quem fixa mensagens.
    "canPinMessages",
}


def _open(chat_app: ChatTestApp, user_id: str, colleague: str) -> Any:
    return chat_app.client.post(URL, json={"userId": colleague}, headers=token(user_id))


def _seed(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active", None, name="Ana Souza")
    chat_app.users.put("u-2", "active", None, name="Bruno Costa")


def test_cenario_1_2_cria_na_primeira_vez_com_201(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    response = _open(chat_app, "u-1", "u-2")

    assert response.status_code == 201
    data = response.json()["data"]
    assert set(data) <= DETAIL_KEYS
    assert data["type"] == "direct"
    assert data["counterpart"]["id"] == "u-2" and data["counterpart"]["name"] == "Bruno Costa"
    assert data["participantsCount"] == 2
    assert data["readOnly"] is False
    assert data["viewer"].items() >= {
        "role": "member",
        "canPublish": True,
        "canManageParticipants": False,
        "canLeave": False,
        "canModerateMessages": False,
        "canPinMessages": True,
    }.items()
    assert "owner" not in data and "channelKind" not in data and "name" not in data


def test_cenario_1_3_segunda_vez_devolve_a_mesma_com_200(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    first = _open(chat_app, "u-1", "u-2").json()["data"]

    again = _open(chat_app, "u-1", "u-2")
    reverse = _open(chat_app, "u-2", "u-1")

    assert again.status_code == 200 and reverse.status_code == 200
    assert again.json()["data"]["id"] == first["id"] == reverse.json()["data"]["id"]
    assert reverse.json()["data"]["counterpart"]["id"] == "u-1"


def test_cenario_1_4_colega_inativo_sem_conversa_responde_409(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.users.put("u-9", "inactive")

    response = _open(chat_app, "u-1", "u-9")

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "CONVERSATION_USER_UNAVAILABLE"
    assert error["details"] == {"unavailableUserIds": ["u-9"]}


@pytest.mark.parametrize("status", ["invited", None])
def test_colega_nao_ativo_ou_inexistente_responde_409(
    chat_app: ChatTestApp, status: str | None
) -> None:
    _seed(chat_app)
    if status:
        chat_app.users.put("u-9", status)
    response = _open(chat_app, "u-1", "u-9")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_USER_UNAVAILABLE"


def test_cenario_1_4_conversa_existente_com_colega_inativo_fica_so_leitura(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    created = _open(chat_app, "u-1", "u-2").json()["data"]
    chat_app.users.put("u-2", "inactive", name="Bruno Costa")

    response = _open(chat_app, "u-1", "u-2")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["id"] == created["id"]
    assert data["readOnly"] is True
    assert data["counterpart"]["status"] == "inactive"
    assert data["viewer"]["canPublish"] is False


def test_caso_de_borda_consigo_mesmo_responde_400(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    response = _open(chat_app, "u-1", "u-1")
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "userId"


def test_autenticado_que_nao_esta_ativo_responde_409(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.users.put("u-1", "inactive")
    response = _open(chat_app, "u-1", "u-2")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "userId"),
        ({"userId": ""}, "userId"),
        ({"userId": "x" * 65}, "userId"),
        ({"userId": "u-2", "extra": "segredo"}, "extra"),
    ],
)
def test_corpo_invalido_responde_400(
    chat_app: ChatTestApp, body: dict[str, Any], field: str
) -> None:
    response = chat_app.client.post(URL, json=body, headers=token("u-1"))
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == field
    assert "segredo" not in response.text


def test_sem_usuarios_responde_503(chat_app: ChatTestApp) -> None:
    chat_app.users.down = True
    response = _open(chat_app, "u-1", "u-2")
    assert response.status_code == 503


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    assert chat_app.client.post(URL, json={"userId": "u-2"}).status_code == 401


def test_usuarios_fora_do_ar_depois_de_gravar_nao_vira_503(chat_app: ChatTestApp) -> None:
    """A conversa criada e montada com a consulta feita antes de gravar (revisao do #159)."""

    _seed(chat_app)
    original = chat_app.users.lookup

    def consultar_e_cair(ids, correlation_id):  # type: ignore[no-untyped-def]
        resposta = original(ids, correlation_id)
        chat_app.users.down = True
        return resposta

    chat_app.users.lookup = consultar_e_cair  # type: ignore[method-assign]

    response = _open(chat_app, "u-1", "u-2")

    assert response.status_code == 201, response.text
    assert response.json()["data"]["counterpart"]["name"] == "Bruno Costa"


# `viewer.requestStatus` (SPEC-023, T023).


def test_viewer_request_status_so_para_quem_recebe(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    created = _open(chat_app, "u-1", "u-2").json()["data"]

    mine = chat_app.client.get(f"/api/v1/chat/conversations/{created['id']}", headers=token("u-1"))
    theirs = chat_app.client.get(
        f"/api/v1/chat/conversations/{created['id']}", headers=token("u-2")
    )

    assert set(theirs.json()["data"]["viewer"]) <= VIEWER_KEYS
    # Quem abriu tem a conversa aceita: o campo fica ausente.
    assert "requestStatus" not in mine.json()["data"]["viewer"]
    assert theirs.json()["data"]["viewer"]["requestStatus"] == "pending"


# Perfil restrito na abertura (SPEC-023, T037; cenario 2.2).


def test_colega_restrito_sem_a_permissao_responde_403_sem_criar(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.users.put("rh", "active", None, chat_permissions=["chat.restrictedProfile.apply"])

    response = _open(chat_app, "u-1", "rh")

    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": "chat.restrictedProfiles.contact"}
    with chat_app.session_factory() as session:
        count = session.execute(
            text("SELECT count(*) FROM conversations WHERE type = 'direct'")
        ).scalar_one()
    assert count == 0
