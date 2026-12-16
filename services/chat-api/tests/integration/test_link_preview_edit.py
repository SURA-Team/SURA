"""Edicao com a previa de link (SPEC-032, T073; caso de borda "mensagem editada"; N12;
pesquisa R10).

A regra da previa na edicao de `editMessage` (SPEC-031):

- `linkPreviewId` ausente: a previa fica se o primeiro link do texto novo e o mesmo, e sai
  se o link mudou ou sumiu;
- `null`: a previa sai;
- um `id` valido: a previa nova entra no lugar da anterior;
- um `id` que nao confere: a mensagem fica sem previa, sem erro.

A previa que sai volta a nao ter mensagem e vence na hora, para a limpeza das nao usadas
(N13). A formatacao vale no texto novo, e o `message.updated` leva a `Message` com a
previa nova. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import MESSAGE
from chat_realtime import connect, create_group, now, receive_json_within, unit_of_work
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from link_preview_fakes import PAGE_WITH_DATA
from sqlalchemy import Engine, text

from chat_api.domain.link_preview import LinkPreview

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"
MESSAGES = "/api/v1/chat/conversations/{}/messages"
URL = "https://exemplo.com.br/escala"
OTHER_URL = "https://outro.exemplo.com.br/pagina"

# Ausente no pedido: diferente de `null` (N12).
ABSENT: Any = object()


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def _preview(
    engine: Engine,
    *,
    user_id: str = "u-1",
    url: str = URL,
    created_at: datetime | None = None,
    ready: bool = True,
) -> str:
    preview_id = str(uuid.uuid4())
    if ready:
        preview = LinkPreview.ready(
            id=preview_id,
            requested_by_user_id=user_id,
            url=url,
            metadata=PAGE_WITH_DATA,
            created_at=created_at or now(),
            ttl_seconds=3600,
        )
    else:
        preview = LinkPreview.unavailable(
            id=preview_id,
            requested_by_user_id=user_id,
            url=url,
            created_at=created_at or now(),
            ttl_seconds=3600,
        )
    with unit_of_work(engine)() as repos:
        repos.link_previews.add(preview)
    return preview_id


def _send_with_preview(
    chat_app: ChatTestApp, engine: Engine, conversation_id: str, body: str = f"Escala: {URL}"
) -> tuple[dict[str, Any], str]:
    preview_id = _preview(engine)
    response = chat_app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": str(uuid.uuid4()), "body": body, "linkPreviewId": preview_id},
        headers=token("u-1"),
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["linkPreview"]["id"] == preview_id
    return data, preview_id


def _edit(
    chat_app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    body: str,
    link_preview_id: Any = ABSENT,
) -> Any:
    payload: dict[str, Any] = {"body": body}
    if link_preview_id is not ABSENT:
        payload["linkPreviewId"] = link_preview_id
    return chat_app.client.patch(
        MESSAGE.format(conversation_id, message_id), json=payload, headers=token("u-1")
    )


def _row(engine: Engine, preview_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT message_id, expires_at FROM link_previews WHERE id = :id"),
            {"id": uuid.UUID(preview_id)},
        ).one()


def _assert_returned_to_cleanup(engine: Engine, preview_id: str) -> None:
    """A previa tirada fica sem mensagem, vencida, e a limpeza a apaga (N13)."""

    row = _row(engine, preview_id)
    assert row.message_id is None
    assert row.expires_at <= now()
    with unit_of_work(engine)() as repos:
        repos.link_previews.delete_expired_unattached(now() + timedelta(seconds=1))
    with engine.connect() as connection:
        remaining = connection.execute(
            text("SELECT count(*) FROM link_previews WHERE id = :id"),
            {"id": uuid.UUID(preview_id)},
        ).scalar_one()
    assert remaining == 0


def test_ausente_com_o_mesmo_primeiro_link_mantem_a_previa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)

    # Correcao de digitacao, com o mesmo link (N12).
    response = _edit(chat_app, conversation_id, sent["id"], f"Escala da semana: {URL}")

    assert response.status_code == 200
    data = response.json()["data"]
    assert_openapi_schema(data, "Message")
    assert data["linkPreview"]["id"] == preview_id
    assert str(_row(clean_engine, preview_id).message_id) == sent["id"]


@pytest.mark.parametrize(
    "body",
    [f"Escala: {OTHER_URL}", "Escala sem link"],
    ids=["outro-link", "sem-link"],
)
def test_ausente_com_outro_primeiro_link_tira_a_previa(
    chat_app: ChatTestApp, clean_engine: Engine, body: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)

    response = _edit(chat_app, conversation_id, sent["id"], body)

    assert response.status_code == 200
    assert "linkPreview" not in response.json()["data"]
    _assert_returned_to_cleanup(clean_engine, preview_id)


def test_null_tira_a_previa_mesmo_com_o_mesmo_link(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)

    response = _edit(chat_app, conversation_id, sent["id"], f"Escala nova: {URL}", None)

    assert response.status_code == 200
    data = response.json()["data"]
    assert_openapi_schema(data, "Message")
    assert "linkPreview" not in data
    _assert_returned_to_cleanup(clean_engine, preview_id)


def test_id_valido_troca_a_previa(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, old_id = _send_with_preview(chat_app, clean_engine, conversation_id)
    new_id = _preview(clean_engine, url=OTHER_URL)

    response = _edit(chat_app, conversation_id, sent["id"], f"Escala: {OTHER_URL}", new_id)

    assert response.status_code == 200
    data = response.json()["data"]
    assert_openapi_schema(data, "Message")
    assert data["linkPreview"]["id"] == new_id
    assert data["linkPreview"]["url"] == OTHER_URL
    assert str(_row(clean_engine, new_id).message_id) == sent["id"]
    _assert_returned_to_cleanup(clean_engine, old_id)


def test_id_da_previa_atual_com_o_mesmo_link_a_mantem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)

    response = _edit(chat_app, conversation_id, sent["id"], f"Escala nova: {URL}", preview_id)

    assert response.status_code == 200
    assert response.json()["data"]["linkPreview"]["id"] == preview_id
    assert str(_row(clean_engine, preview_id).message_id) == sent["id"]


@pytest.mark.parametrize(
    "case",
    ["de-outra-pessoa", "vencida", "indisponivel", "segundo-link", "inexistente", "usada"],
)
def test_id_que_nao_confere_tira_a_previa_sem_erro(
    chat_app: ChatTestApp, clean_engine: Engine, case: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, old_id = _send_with_preview(chat_app, clean_engine, conversation_id)
    body = f"Escala: {OTHER_URL}"
    if case == "de-outra-pessoa":
        new_id = _preview(clean_engine, user_id="u-2", url=OTHER_URL)
    elif case == "vencida":
        new_id = _preview(clean_engine, url=OTHER_URL, created_at=now() - timedelta(hours=2))
    elif case == "indisponivel":
        new_id = _preview(clean_engine, url=OTHER_URL, ready=False)
    elif case == "segundo-link":
        new_id = _preview(clean_engine, url=OTHER_URL)
        body = f"{URL} e depois {OTHER_URL}"
    elif case == "inexistente":
        new_id = str(uuid.uuid4())
    else:
        # A previa de outra mensagem nao serve para esta (uma previa, uma mensagem).
        _other, new_id = _send_with_preview(
            chat_app, clean_engine, conversation_id, f"Outra: {URL}"
        )
        body = f"Escala outra vez: {URL}"

    response = _edit(chat_app, conversation_id, sent["id"], body, new_id)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["body"] == body
    assert "linkPreview" not in data
    _assert_returned_to_cleanup(clean_engine, old_id)


def test_id_fora_do_formato_responde_400_no_campo_link_preview_id(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)

    response = _edit(chat_app, conversation_id, sent["id"], "Texto novo", "nao-e-uuid")

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "linkPreviewId"}
    assert str(_row(clean_engine, preview_id).message_id) == sent["id"]


def test_mesmo_texto_nao_olha_link_preview_id(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)

    # Repeticao sem mudanca (N8 da SPEC-031): a mensagem volta como esta, com a previa.
    response = _edit(chat_app, conversation_id, sent["id"], sent["body"], None)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["linkPreview"]["id"] == preview_id
    assert "editedAt" not in data
    assert str(_row(clean_engine, preview_id).message_id) == sent["id"]


def test_formatacao_vale_no_texto_novo(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent, preview_id = _send_with_preview(chat_app, clean_engine, conversation_id)
    formatted = f"**Escala** _nova_: {URL}"

    response = _edit(chat_app, conversation_id, sent["id"], formatted)

    assert response.status_code == 200
    data = response.json()["data"]
    # `body` guarda a marcacao como foi escrita (R1); a previa segue o mesmo primeiro link.
    assert data["body"] == formatted
    assert data["linkPreview"]["id"] == preview_id
    listed = chat_app.client.get(f"{LIST}/{conversation_id}", headers=token("u-2"))
    assert listed.status_code == 200
    assert listed.json()["data"]["lastMessage"]["body"] == f"Escala nova: {URL}"


def test_message_updated_leva_a_previa_nova(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(realtime_app, clean_engine)

    with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-2") as member:
        sent, old_id = _send_with_preview(realtime_app, clean_engine, conversation_id)
        for websocket in (author, member):
            assert receive_json_within(websocket)["type"] == "message.created"
        new_id = _preview(clean_engine, url=OTHER_URL)

        response = _edit(
            realtime_app, conversation_id, sent["id"], f"Escala: {OTHER_URL}", new_id
        )
        assert response.status_code == 200

        for websocket in (author, member):
            event = receive_json_within(websocket)
            assert event["type"] == "message.updated"
            assert_asyncapi_schema(event, "MessageUpdatedEvent")
            message = event["data"]["message"]
            assert message["id"] == sent["id"]
            assert message["linkPreview"]["id"] == new_id
            assert message["linkPreview"]["url"] == OTHER_URL

        # Tirada pelo `null`: o evento chega sem a previa.
        response = _edit(realtime_app, conversation_id, sent["id"], f"Escala! {OTHER_URL}", None)
        assert response.status_code == 200
        for websocket in (author, member):
            event = receive_json_within(websocket)
            assert event["type"] == "message.updated"
            assert "linkPreview" not in event["data"]["message"]
    assert _row(clean_engine, old_id).message_id is None
