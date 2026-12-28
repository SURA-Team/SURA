"""`MessageSearchResult.requestStatus` contra o Contrato OpenAPI de Chat (SPEC-033, T027).

O resultado de uma solicitacao ainda nao aceita traz `requestStatus` `pending` ou
`archived`, conferido contra `MessageSearchPage` (em `search_data`) e contra
`MessageSearchResult`; o da conversa aceita vem sem o campo. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_search import BASE, search_data, send
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.mark.parametrize(("action", "expected"), [(None, "pending"), ("archive", "archived")])
def test_request_status_do_resultado_de_solicitacao(
    chat_app: ChatTestApp, clean_engine: Engine, action: str | None, expected: str
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    )
    conversation_id = response.json()["data"]["id"]
    send(chat_app, conversation_id, "u-1", "Bom dia, tudo certo?")
    if action is not None:
        archived = chat_app.client.post(
            f"{BASE}/conversation-requests/{conversation_id}/{action}", headers=token("u-2")
        )
        assert archived.status_code in (200, 204), archived.text

    [item] = search_data(chat_app, "u-2", q="bom dia")["items"]
    assert_openapi_schema(item, "MessageSearchResult")
    assert item["requestStatus"] == expected

    [own] = search_data(chat_app, "u-1", q="bom dia")["items"]
    assert_openapi_schema(own, "MessageSearchResult")
    assert "requestStatus" not in own
