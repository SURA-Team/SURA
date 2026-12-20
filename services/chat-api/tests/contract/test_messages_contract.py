"""Contrato de `sendMessage` e `listConversationMessages` (SPEC-024, T026; cenarios 1.1,
1.3, 1.5 e 1.6), conferido contra os esquemas do Contrato OpenAPI de Chat."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

pytestmark = requires_postgres

MESSAGES = "/api/v1/chat/conversations/{}/messages"


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def _send(
    chat_app: ChatTestApp, conversation_id: str, user_id: str, body: str = "oi", **extra: Any
) -> Any:
    payload = {"clientMessageId": str(uuid.uuid4()), "body": body, **extra}
    return chat_app.client.post(
        MESSAGES.format(conversation_id), json=payload, headers=token(user_id)
    )


def _list(chat_app: ChatTestApp, conversation_id: str, user_id: str, **params: Any) -> Any:
    return chat_app.client.get(
        MESSAGES.format(conversation_id), params=params, headers=token(user_id)
    )


def _count(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM messages")).scalar_one()


def test_cenario_1_1_envio_grava_e_responde_201(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    client_id = str(uuid.uuid4())
    body = "Bom dia! 🌞\nO quarto 204 já está liberado.\tObrigado"

    response = _send(chat_app, conversation_id, "u-1", body, clientMessageId=client_id)

    assert response.status_code == 201
    payload = response.json()
    assert_openapi_schema(payload, "MessageEnvelope")
    data = payload["data"]
    assert data["conversationId"] == conversation_id
    assert data["seq"] == 1
    assert data["author"] == {"id": "u-1", "name": "Ana Souza", "status": "active"}
    # Gravado como foi escrito, com quebra de linha, tabulacao e emoji.
    assert data["body"] == body
    assert data["clientMessageId"] == client_id
    assert data["createdAt"].endswith("Z")
    # SPEC-031: `kind` padrao e o prazo de edicao so ao autor, contado do envio (R3).
    assert data["kind"] == "text"
    assert _instant(data["editableUntil"]) - _instant(data["createdAt"]) == timedelta(
        seconds=900
    )
    assert "editedAt" not in data
    assert "deletion" not in data


@pytest.mark.parametrize(
    "body",
    ["", "   \n\t ", "a" * 4001, "oi\x00", "oi\x1b[31m"],
    ids=["vazio", "so-espacos", "4001-caracteres", "nulo", "escape"],
)
def test_cenarios_1_5_e_1_6_texto_invalido_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, body: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = _send(chat_app, conversation_id, "u-1", body)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "body"}
    # Nunca ecoa o texto recebido (ADR-011).
    assert body.strip() == "" or body[:3] not in response.text
    assert _count(clean_engine) == 0


def test_4000_pontos_de_codigo_sao_aceitos(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = _send(chat_app, conversation_id, "u-1", "😀" * 4000)

    assert response.status_code == 201
    assert response.json()["data"]["body"] == "😀" * 4000


@pytest.mark.parametrize(
    "payload",
    [
        {"body": "oi"},
        {"clientMessageId": "nao-e-uuid", "body": "oi"},
        {"clientMessageId": str(uuid.uuid4()), "body": "oi", "extra": 1},
    ],
    ids=["sem-client-id", "client-id-invalido", "campo-desconhecido"],
)
def test_corpo_fora_do_esquema_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, payload: dict[str, Any]
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = chat_app.client.post(
        MESSAGES.format(conversation_id), json=payload, headers=token("u-1")
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_cenario_1_3_lista_as_mais_recentes_e_as_depois_de_after_seq(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    for index in range(4):
        assert _send(chat_app, conversation_id, "u-1", f"m{index + 1}").status_code == 201
    assert _send(chat_app, conversation_id, "u-2", "m5").status_code == 201

    latest = _list(chat_app, conversation_id, "u-1", limit=3)
    after = _list(chat_app, conversation_id, "u-1", afterSeq=1, limit=3)
    tail = _list(chat_app, conversation_id, "u-1", afterSeq=4)

    for response in (latest, after, tail):
        assert response.status_code == 200
        data = response.json()["data"]
        assert set(data) == {"items", "hasMore", "hasMoreBefore", "hasMoreAfter"}
        for item in data["items"]:
            assert_openapi_schema(item, "Message")
    assert [m["seq"] for m in latest.json()["data"]["items"]] == [3, 4, 5]
    assert latest.json()["data"]["hasMore"] is True
    assert [m["seq"] for m in after.json()["data"]["items"]] == [2, 3, 4]
    assert after.json()["data"]["hasMore"] is True
    assert [m["seq"] for m in tail.json()["data"]["items"]] == [5]
    assert tail.json()["data"]["hasMore"] is False
    # `clientMessageId` so nas mensagens do proprio colaborador.
    by_seq = {m["seq"]: m for m in latest.json()["data"]["items"]}
    assert "clientMessageId" in by_seq[4]
    assert "clientMessageId" not in by_seq[5]
    # SPEC-031: `editableUntil` so nas mensagens do proprio colaborador; `kind` em todas.
    assert "editableUntil" in by_seq[4]
    assert "editableUntil" not in by_seq[5]
    assert {m["kind"] for m in latest.json()["data"]["items"]} == {"text"}
    assert by_seq[5]["author"]["name"] == "Bruno Costa"


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"afterSeq": -1}, {"desdeSeq": 3}],
    ids=["limit-0", "limit-101", "after-negativo", "parametro-desconhecido"],
)
def test_consulta_invalida_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, params: dict[str, int]
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = _list(chat_app, conversation_id, "u-1", **params)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_quem_nao_participa_nao_le_nem_escreve(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    chat_app.users.put("u-3")

    for response in (
        _list(chat_app, conversation_id, "u-3"),
        _send(chat_app, conversation_id, "u-3"),
        _list(chat_app, str(uuid.uuid4()), "u-1"),
    ):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"


# SPEC-032, T039: envio com a previa de link (cenarios 2.1 e 2.4). A busca e um duble.

LINK_PREVIEWS = "/api/v1/chat/link-previews"
PREVIEW_URL = "https://exemplo.com.br/escala"


def _preview_id(chat_app: ChatTestApp, user_id: str = "u-1") -> str:
    from link_preview_fakes import PAGE_WITH_DATA, install_link_preview_fakes

    fakes = install_link_preview_fakes(chat_app.client.app)
    fakes.pages.pages[PREVIEW_URL] = PAGE_WITH_DATA
    response = chat_app.client.post(
        LINK_PREVIEWS, json={"url": PREVIEW_URL}, headers=token(user_id)
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]["preview"]["id"]


def test_cenario_2_1_envio_com_link_preview_id_devolve_a_previa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    preview_id = _preview_id(chat_app)

    response = _send(
        chat_app,
        conversation_id,
        "u-1",
        f"Escala da semana em {PREVIEW_URL}",
        linkPreviewId=preview_id,
    )

    assert response.status_code == 201
    payload = response.json()
    assert_openapi_schema(payload, "MessageEnvelope")
    preview = payload["data"]["linkPreview"]
    assert_openapi_schema(preview, "LinkPreview")
    assert preview["id"] == preview_id
    assert preview["url"] == PREVIEW_URL
    assert preview["title"] == "Escala da semana"
    assert preview["hasImage"] is True

    # `listConversationMessages` devolve a mesma previa a quem participa.
    listed = _list(chat_app, conversation_id, "u-2")
    assert listed.status_code == 200
    [item] = listed.json()["data"]["items"]
    assert_openapi_schema(item, "Message")
    assert item["linkPreview"] == preview


def test_cenario_2_4_sem_link_preview_id_sai_sem_previa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    _preview_id(chat_app)

    response = _send(chat_app, conversation_id, "u-1", f"Escala em {PREVIEW_URL}")

    assert response.status_code == 201
    assert_openapi_schema(response.json(), "MessageEnvelope")
    assert "linkPreview" not in response.json()["data"]
    [item] = _list(chat_app, conversation_id, "u-1").json()["data"]["items"]
    assert "linkPreview" not in item


@pytest.mark.parametrize("value", ["nao-e-uuid", None, 123], ids=["texto", "null", "numero"])
def test_link_preview_id_fora_do_formato_responde_400_no_campo(
    chat_app: ChatTestApp, clean_engine: Engine, value: object
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = _send(chat_app, conversation_id, "u-1", PREVIEW_URL, linkPreviewId=value)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "linkPreviewId"}
    assert _count(clean_engine) == 0


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


# SPEC-031, T009: `kind` no envio.


def test_kind_text_explicito_e_aceito(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = _send(chat_app, conversation_id, "u-1", "oi", kind="text")

    assert response.status_code == 201
    assert_openapi_schema(response.json(), "MessageEnvelope")
    assert response.json()["data"]["kind"] == "text"
    with clean_engine.connect() as connection:
        assert connection.execute(text("SELECT kind FROM messages")).scalar_one() == "text"


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        # `sticker` passou a valer na SPEC-030 (historia 4) e `audio` na SPEC-029; `video`
        # nao existe.
        ({"kind": "video", "body": "oi"}, "kind"),
        ({"kind": "text"}, "body"),
        ({}, "body"),
        ({"body": None}, "body"),
    ],
    ids=["kind-desconhecido", "text-sem-body", "sem-body", "body-nulo"],
)
def test_entrada_do_envio_com_kind_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, payload: dict[str, Any], field: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = chat_app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": str(uuid.uuid4()), **payload},
        headers=token("u-1"),
    )

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field}
    assert "sticker" not in response.text
    assert _count(clean_engine) == 0


def test_repeticao_com_kind_explicito_devolve_a_mesma_mensagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    client_id = str(uuid.uuid4())

    first = _send(chat_app, conversation_id, "u-1", "oi", clientMessageId=client_id)
    again = _send(chat_app, conversation_id, "u-1", "oi", clientMessageId=client_id, kind="text")

    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json()["data"]["id"] == first.json()["data"]["id"]
    assert _count(clean_engine) == 1


# --- SPEC-025 (T017; cenario 1.1): `deliveryStatus` --------------------------------------


def test_cenario_1_1_envio_devolve_delivery_status_sent(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    from chat_receipts import open_conversation

    from chat_api.domain.conversation import ConversationType

    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    direct_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    group_id = open_conversation(clean_engine, ConversationType.GROUP, "u-1", "u-2")

    for conversation_id in (direct_id, group_id):
        response = _send(chat_app, conversation_id, "u-1")
        assert response.status_code == 201, response.text
        assert_openapi_schema(response.json(), "MessageEnvelope")
        assert response.json()["data"]["deliveryStatus"] == "sent"


def test_cenario_1_1_lista_traz_delivery_status_so_nas_mensagens_proprias(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    from chat_receipts import open_conversation

    from chat_api.domain.conversation import ConversationType

    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    assert _send(chat_app, conversation_id, "u-1", "minha").status_code == 201
    assert _send(chat_app, conversation_id, "u-2", "do colega").status_code == 201

    for viewer, own_seq, other_seq in (("u-1", 1, 2), ("u-2", 2, 1)):
        response = _list(chat_app, conversation_id, viewer)
        assert response.status_code == 200
        by_seq = {m["seq"]: m for m in response.json()["data"]["items"]}
        for item in by_seq.values():
            assert_openapi_schema(item, "Message")
        assert by_seq[own_seq]["deliveryStatus"] in {"sent", "delivered", "read"}
        assert "deliveryStatus" not in by_seq[other_seq]


def test_canal_nao_traz_delivery_status(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    from chat_receipts import open_conversation

    from chat_api.domain.conversation import ConversationType

    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.CHANNEL, "u-1", "u-2")

    sent = _send(chat_app, conversation_id, "u-1")
    listed = _list(chat_app, conversation_id, "u-1")

    assert sent.status_code == 201, sent.text
    assert "deliveryStatus" not in sent.json()["data"]
    assert all("deliveryStatus" not in m for m in listed.json()["data"]["items"])
