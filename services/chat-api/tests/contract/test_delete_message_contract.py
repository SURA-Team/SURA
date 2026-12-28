"""Contrato de `deleteMessage` pelo autor (SPEC-031, T049; cenarios 2.1 e 2.2; D-031-1).

Conferido contra os esquemas do Contrato OpenAPI de Chat. A remocao pela moderacao e a
T064. Roda com o PostgreSQL de teste.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import backdate, delete, requires_edit_core, send
from chat_moderation import until_moderation
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

pytestmark = [requires_postgres, requires_edit_core]

BASE = "/api/v1/chat/conversations"
PUBLISH_GENERAL = "chat.generalChannel.publish"
WINDOW = 900
# Os campos da mensagem excluida (lista fechada, pesquisa R1), com `clientMessageId` so
# para o autor.
DELETED_FIELDS = {"id", "conversationId", "seq", "author", "kind", "createdAt", "deletion"}


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def _assert_error(response: Any, status: int, code: str) -> dict[str, Any]:
    assert response.status_code == status, response.text
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == code
    assert_openapi_schema(payload, "Error")
    return payload["error"]


def _stored(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT body, deleted_at, deleted_by_user_id, deletion_reason"
                " FROM messages WHERE id = :id"
            ),
            {"id": message_id},
        ).one()


def _summary(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    items = chat_app.client.get(BASE, headers=token(user_id)).json()["data"]["items"]
    return next(item for item in items if item["id"] == conversation_id)


def test_cenario_2_1_autor_exclui_e_recebe_o_aviso_sem_o_texto(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Texto enviado por engano")

    response = delete(chat_app, conversation_id, sent["id"], "u-1")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert_openapi_schema(payload, "MessageEnvelope")
    data = payload["data"]
    assert set(data) == DELETED_FIELDS | {"clientMessageId"}
    assert (data["id"], data["seq"], data["kind"]) == (sent["id"], sent["seq"], "text")
    assert data["createdAt"] == sent["createdAt"]
    assert data["author"]["id"] == "u-1"
    assert data["deletion"]["by"] == "author"
    assert data["deletion"]["deletedAt"]
    assert "Texto enviado" not in response.text
    # Exclusao logica: o texto continua no banco (ADR-059, item 5).
    stored = _stored(clean_engine, sent["id"])
    assert stored.body == "Texto enviado por engano"
    assert (stored.deleted_by_user_id, stored.deletion_reason) == ("u-1", "author")


def test_cenario_2_1_a_lista_de_conversas_traz_a_previa_sem_o_texto(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Texto sigiloso")
    assert delete(chat_app, conversation_id, sent["id"], "u-1").status_code == 200

    for user_id in ("u-1", "u-2"):
        preview = _summary(chat_app, conversation_id, user_id)["lastMessage"]
        assert_openapi_schema(preview, "MessagePreview")
        assert "body" not in preview
        assert preview["deletion"]["by"] == "author"
        assert (preview["id"], preview["seq"], preview["kind"]) == (
            sent["id"],
            sent["seq"],
            "text",
        )


def test_cenario_2_2_depois_do_prazo_responde_409_sem_excluir(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    backdate(clean_engine, sent["id"], WINDOW + 1)

    response = delete(chat_app, conversation_id, sent["id"], "u-1")

    error = _assert_error(response, 409, "MESSAGE_WINDOW_EXPIRED")
    assert "Bom dia" not in str(error)
    assert _stored(clean_engine, sent["id"]).deleted_at is None


def test_d_031_1_repeticao_responde_200_com_o_mesmo_aviso(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    first = delete(chat_app, conversation_id, sent["id"], "u-1")
    assert first.status_code == 200, first.text
    deleted_at = _stored(clean_engine, sent["id"]).deleted_at
    # A nova tentativa chega depois do prazo e continua 200, sem nova gravacao.
    backdate(clean_engine, sent["id"], WINDOW + 1)

    again = delete(chat_app, conversation_id, sent["id"], "u-1")

    assert again.status_code == 200, again.text
    assert_openapi_schema(again.json(), "MessageEnvelope")
    assert again.json()["data"]["deletion"] == first.json()["data"]["deletion"]
    assert _stored(clean_engine, sent["id"]).deleted_at == deleted_at


@until_moderation
def test_mensagem_de_outra_pessoa_responde_409_ate_a_moderacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    # A regra de quem modera (dono do grupo ou `chat.messages.moderate`) e a T069, que
    # espera o merge do #210; ate la, o participante comum recebe 409.
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    _assert_error(
        delete(chat_app, conversation_id, sent["id"], "u-2"),
        409,
        "CONVERSATION_ACTION_NOT_ALLOWED",
    )
    assert _stored(clean_engine, sent["id"]).deleted_at is None


def test_n3_autor_exclui_no_canal_geral_sem_a_permissao_de_publicar(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    items = chat_app.client.get(BASE, headers=token("u-1")).json()["data"]["items"]
    general_id = next(i["id"] for i in items if i.get("channelKind") == "general")
    sent = send(chat_app, general_id, token("u-1", PUBLISH_GENERAL), "Aviso")

    response = delete(chat_app, general_id, sent["id"], token("u-1"))

    assert response.status_code == 200, response.text
    assert response.json()["data"]["deletion"]["by"] == "author"


def test_mensagem_inexistente_responde_404_message_not_found(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    other_id = create_group(clean_engine, "u-1", "u-2", name="Outro")
    sent = send(chat_app, other_id, token("u-1"))

    for message_id in (str(uuid.uuid4()), "nao-e-uuid", sent["id"]):
        _assert_error(
            delete(chat_app, conversation_id, message_id, "u-1"), 404, "MESSAGE_NOT_FOUND"
        )
    assert _stored(clean_engine, sent["id"]).deleted_at is None


def test_conversa_inexistente_ou_sem_participacao_responde_404_conversation_not_found(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    chat_app.users.put("u-9")
    sent = send(chat_app, conversation_id, token("u-1"))

    _assert_error(
        delete(chat_app, conversation_id, sent["id"], "u-9"), 404, "CONVERSATION_NOT_FOUND"
    )
    _assert_error(
        delete(chat_app, str(uuid.uuid4()), sent["id"], "u-1"), 404, "CONVERSATION_NOT_FOUND"
    )


def test_os_demais_participantes_leem_o_aviso_sem_o_texto_nem_o_client_message_id(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Texto sigiloso")
    assert delete(chat_app, conversation_id, sent["id"], "u-1").status_code == 200

    response = chat_app.client.get(f"{BASE}/{conversation_id}/messages", headers=token("u-2"))

    assert response.status_code == 200, response.text
    [item] = response.json()["data"]["items"]
    assert set(item) == DELETED_FIELDS
    assert item["seq"] == sent["seq"]
    assert "Texto sigiloso" not in response.text
