"""`Message.viewerMarks` contra o Contrato OpenAPI de Chat e o Contrato WebSocket do Chat
(SPEC-034, T040; pesquisa R7 e N5).

`listConversationMessages` traz `viewerMarks` em cada mensagem, inclusive nas sem
marcacao; `sendMessage` e o `message.created` nao o trazem. Arquivo proprio, fora do teste
de mensagens que a SPEC-031 muda. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import send
from chat_realtime import connect, create_group, receive_json_within
from chat_saved import conversation_messages, favorite
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from sqlalchemy import Engine, text

pytestmark = requires_postgres


def test_lista_de_mensagens_traz_viewer_marks_em_cada_mensagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    ids = [send(chat_app, group_id, "u-2", body=f"Aviso {n}")["id"] for n in range(3)]
    favorite(chat_app, group_id, ids[1], "dono")

    response = conversation_messages(chat_app, group_id, "dono")

    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    for item in items:
        assert_openapi_schema(item, "Message")
    assert [item["viewerMarks"]["favorite"] for item in items] == [False, True, False]
    assert all(item["viewerMarks"]["categories"] == [] for item in items)


def test_categorias_marcadas_vem_no_viewer_marks(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    """As categorias da pessoa saem do mesmo leitor; gravadas por SQL ate a historia 3."""

    chat_app.users.put("dono")
    group_id = create_group(clean_engine, "dono")
    message_id = send(chat_app, group_id, "dono")["id"]
    category_ids = [_category(clean_engine, "dono", name) for name in ("Escalas", "VIP")]
    for category_id in category_ids:
        _mark(clean_engine, "dono", category_id, message_id, group_id)
    other = _category(clean_engine, "u-9", "Alheia")
    _mark(clean_engine, "u-9", other, message_id, group_id)

    [item] = conversation_messages(chat_app, group_id, "dono").json()["data"]["items"]

    assert_openapi_schema(item, "Message")
    assert item["viewerMarks"] == {
        "favorite": False,
        "categories": [
            {"id": category_ids[0], "name": "Escalas"},
            {"id": category_ids[1], "name": "VIP"},
        ],
    }


def test_envio_e_evento_nao_trazem_viewer_marks(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        realtime_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    earlier = send(realtime_app, group_id, "dono")["id"]
    favorite(realtime_app, group_id, earlier, "dono")

    with connect(realtime_app, "dono") as websocket:
        response = realtime_app.client.post(
            f"/api/v1/chat/conversations/{group_id}/messages",
            json={"clientMessageId": str(uuid.uuid4()), "body": "Novo aviso"},
            headers=token("dono"),
        )
        event = receive_json_within(websocket)

    assert response.status_code == 201, response.text
    assert "viewerMarks" not in response.json()["data"]
    assert event["type"] == "message.created"
    assert_asyncapi_schema(event, "MessageCreatedEvent")
    assert "viewerMarks" not in event["data"]["message"]


def _category(engine: Engine, owner: str, name: str) -> str:
    with engine.begin() as connection:
        return str(
            connection.execute(
                text(
                    "INSERT INTO message_categories"
                    " (id, owner_user_id, name, name_key, created_at, updated_at)"
                    " VALUES (gen_random_uuid(), :owner, :name, lower(:name),"
                    " clock_timestamp(), clock_timestamp()) RETURNING id"
                ),
                {"owner": owner, "name": name},
            ).scalar_one()
        )


def _mark(
    engine: Engine, owner: str, category_id: str, message_id: str, conversation_id: str
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO message_category_marks"
                " (category_id, message_id, owner_user_id, conversation_id, created_at)"
                " VALUES (:category, :message, :owner, :conversation, now())"
            ),
            {
                "category": category_id,
                "message": message_id,
                "owner": owner,
                "conversation": conversation_id,
            },
        )

