"""Contrato das operacoes de Solicitacoes (SPEC-023, T022).

`listConversationRequests` (pastas `inbox` e `archived`), `getConversationRequestsSummary`,
`acceptConversationRequest`, `archiveConversationRequest` e `deleteConversationRequest`,
conferidos contra o Contrato OpenAPI de Chat. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from contract_schemas import assert_openapi_schema

pytestmark = requires_postgres

BASE = "/api/v1/chat"
REQUESTS = f"{BASE}/conversation-requests"


def _seed(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")


def _request_from(chat_app: ChatTestApp, sender: str, recipient: str, body: str = "Oi!") -> str:
    """O remetente abre a conversa e envia a primeira mensagem."""

    opened = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": recipient}, headers=token(sender)
    )
    assert opened.status_code in (200, 201), opened.text
    conversation_id = opened.json()["data"]["id"]
    sent = chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(sender),
    )
    assert sent.status_code == 201, sent.text
    return conversation_id


def _list(chat_app: ChatTestApp, user_id: str, **params: Any) -> Any:
    return chat_app.client.get(REQUESTS, params=params, headers=token(user_id))


def test_lista_de_solicitacoes_no_formato_do_contrato(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    conversation_id = _request_from(chat_app, "u-1", "u-2", "Bom dia! " + "x" * 200)

    response = _list(chat_app, "u-2")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"success", "data"}
    assert set(body["data"]) == {"items", "nextCursor"}
    [item] = body["data"]["items"]
    assert_openapi_schema(item, "ConversationRequest")
    assert item["conversationId"] == conversation_id
    assert item["status"] == "pending"
    assert item["sender"]["id"] == "u-1"
    assert len(item["excerpt"]) == 120
    assert item["excerpt"].startswith("Bom dia!")
    assert body["data"]["nextCursor"] is None


def test_pasta_arquivadas_no_formato_do_contrato(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    conversation_id = _request_from(chat_app, "u-1", "u-2")
    archived = chat_app.client.post(
        f"{REQUESTS}/{conversation_id}/archive", headers=token("u-2")
    )
    assert archived.status_code == 204

    inbox = _list(chat_app, "u-2").json()["data"]["items"]
    folder = _list(chat_app, "u-2", folder="archived").json()["data"]["items"]

    assert inbox == []
    assert [item["status"] for item in folder] == ["archived"]
    assert_openapi_schema(folder[0], "ConversationRequest")


def test_resumo_no_formato_do_contrato(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    _request_from(chat_app, "u-1", "u-2")

    response = chat_app.client.get(f"{REQUESTS}/summary", headers=token("u-2"))

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"pendingCount": 1}}
    mine = chat_app.client.get(f"{REQUESTS}/summary", headers=token("u-1"))
    assert mine.json()["data"]["pendingCount"] == 0


@pytest.mark.parametrize("action", ["accept", "archive", "delete"])
def test_acoes_respondem_204_sem_corpo(chat_app: ChatTestApp, action: str) -> None:
    _seed(chat_app)
    conversation_id = _request_from(chat_app, "u-1", "u-2")

    if action == "delete":
        response = chat_app.client.delete(f"{REQUESTS}/{conversation_id}", headers=token("u-2"))
    else:
        response = chat_app.client.post(
            f"{REQUESTS}/{conversation_id}/{action}", headers=token("u-2")
        )

    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.parametrize("action", ["accept", "archive", "delete"])
def test_quem_nao_participa_recebe_404(chat_app: ChatTestApp, action: str) -> None:
    _seed(chat_app)
    chat_app.users.put("u-3")
    conversation_id = _request_from(chat_app, "u-1", "u-2")

    for target in (conversation_id, str(uuid.uuid4()), "nao-e-uuid"):
        if action == "delete":
            response = chat_app.client.delete(f"{REQUESTS}/{target}", headers=token("u-3"))
        else:
            response = chat_app.client.post(
                f"{REQUESTS}/{target}/{action}", headers=token("u-3")
            )
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"


@pytest.mark.parametrize("action", ["archive", "delete"])
def test_conversa_ja_aceita_responde_409(chat_app: ChatTestApp, action: str) -> None:
    _seed(chat_app)
    conversation_id = _request_from(chat_app, "u-1", "u-2")

    # Quem abriu ja tem a conversa aceita.
    if action == "delete":
        response = chat_app.client.delete(f"{REQUESTS}/{conversation_id}", headers=token("u-1"))
    else:
        response = chat_app.client.post(
            f"{REQUESTS}/{conversation_id}/{action}", headers=token("u-1")
        )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


@pytest.mark.parametrize(
    "query",
    [
        "folder=outra",
        "search=a",
        "search=" + "x" * 101,
        "propertyType=resort",
        "limit=0",
        "limit=101",
        "cursor=invalido",
        "folder=inbox&folder=archived",
        "desconhecido=segredo",
    ],
)
def test_parametro_invalido_responde_400(chat_app: ChatTestApp, query: str) -> None:
    _seed(chat_app)

    response = chat_app.client.get(f"{REQUESTS}?{query}", headers=token("u-2"))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "segredo" not in response.text


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    assert chat_app.client.get(REQUESTS).status_code == 401
    assert chat_app.client.get(f"{REQUESTS}/summary").status_code == 401
    assert chat_app.client.post(f"{REQUESTS}/{uuid.uuid4()}/accept").status_code == 401


def test_sem_usuarios_a_lista_responde_503(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    _request_from(chat_app, "u-1", "u-2")
    chat_app.users.down = True

    assert _list(chat_app, "u-2").status_code == 503


# Busca e filtro (SPEC-023, T047).


def test_busca_e_filtro_respondem_no_formato_do_contrato(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("sede", property_type="headquarters")
    chat_app.users.put("u-1", "active", "sede", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    conversation_id = _request_from(chat_app, "u-1", "u-2")

    response = _list(chat_app, "u-2", search="ana", propertyType="headquarters")

    assert response.status_code == 200
    [item] = response.json()["data"]["items"]
    assert_openapi_schema(item, "ConversationRequest")
    assert item["conversationId"] == conversation_id
    assert response.json()["data"]["nextCursor"] is None
