"""Busca e filtro em Solicitacoes (SPEC-023, T048; historia 3; pesquisa R10).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres

pytestmark = requires_postgres

BASE = "/api/v1/chat"
REQUESTS = f"{BASE}/conversation-requests"


def _request_from(chat_app: ChatTestApp, sender: str, body: str = "Oi!") -> str:
    opened = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "eu"}, headers=token(sender)
    )
    assert opened.status_code == 201, opened.text
    conversation_id = opened.json()["data"]["id"]
    sent = chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(sender),
    )
    assert sent.status_code == 201, sent.text
    return conversation_id


def _list(chat_app: ChatTestApp, **params: Any) -> Any:
    return chat_app.client.get(REQUESTS, params=params, headers=token("eu"))


def _seed(chat_app: ChatTestApp) -> dict[str, str]:
    chat_app.structure.put_property("sede", property_type="headquarters")
    chat_app.structure.put_property("hotel", property_type="hotel")
    chat_app.users.put("eu", name="Eva")
    chat_app.users.put("marina", "active", "sede", name="Marina Souza")
    chat_app.users.put("joao", "active", "hotel", name="João Ávila")
    chat_app.users.put("admin", "active", None, name="Administrador")
    return {
        user: _request_from(chat_app, user) for user in ("marina", "joao", "admin")
    }


def _ids(response: Any) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["conversationId"] for item in response.json()["data"]["items"]]


def test_cenario_3_1_filtro_sede_traz_so_quem_esta_lotado_na_sede(
    chat_app: ChatTestApp,
) -> None:
    ids = _seed(chat_app)

    assert _ids(_list(chat_app, propertyType="headquarters")) == [ids["marina"]]
    assert _ids(_list(chat_app, propertyType="hotel")) == [ids["joao"]]


def test_cenario_3_2_busca_por_parte_do_nome_sem_acento_e_caixa(chat_app: ChatTestApp) -> None:
    ids = _seed(chat_app)

    for search in ("avila", "ÁVILA", "joão á"):
        assert _ids(_list(chat_app, search=search)) == [ids["joao"]]


def test_cenario_3_3_busca_e_filtro_sem_resultado_devolvem_lista_vazia(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)

    response = _list(chat_app, search="marina", propertyType="hotel")

    assert _ids(response) == []
    assert response.json()["data"]["nextCursor"] is None


def test_remetente_sem_lotacao_fica_fora_de_qualquer_filtro(chat_app: ChatTestApp) -> None:
    ids = _seed(chat_app)

    for property_type in ("headquarters", "hotel"):
        assert ids["admin"] not in _ids(_list(chat_app, propertyType=property_type))
    assert ids["admin"] in _ids(_list(chat_app, search="admin"))


def test_estrutura_fora_do_ar_com_filtro_e_503_sem_filtro_responde(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    chat_app.structure.down = True

    assert _list(chat_app, propertyType="hotel").status_code == 503
    response = _list(chat_app, search="marina")
    assert response.status_code == 200
    [item] = response.json()["data"]["items"]
    assert "property" not in item["sender"]


def test_paginacao_por_cursor_estavel_com_busca(chat_app: ChatTestApp) -> None:
    chat_app.users.put("eu", name="Eva")
    expected = []
    for number in range(5):
        user = f"rosa-{number}"
        chat_app.users.put(user, name=f"Rosa {number}")
        expected.append(_request_from(chat_app, user))
    chat_app.users.put("outro", name="Bruno")
    _request_from(chat_app, "outro")

    seen: list[str] = []
    cursor = None
    while True:
        params = {"search": "rosa", "limit": 2, **({"cursor": cursor} if cursor else {})}
        data = _list(chat_app, **params).json()["data"]
        seen.extend(item["conversationId"] for item in data["items"])
        cursor = data["nextCursor"]
        if cursor is None:
            break

    # Da atividade mais recente para a mais antiga, sem repetir nem pular.
    assert seen == list(reversed(expected))
