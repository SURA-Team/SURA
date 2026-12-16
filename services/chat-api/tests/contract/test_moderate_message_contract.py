"""Contrato de `deleteMessage` pela moderacao e de `viewer.canModerateMessages` (SPEC-031,
T064; cenarios 3.1 a 3.4 e 3.6; pesquisa R4; ADR-063, itens 2, 5 e 6).

Conferido contra os esquemas do Contrato OpenAPI de Chat. Espera a T067 a T069 (merge do
#210) e roda com o PostgreSQL de teste.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import backdate, delete, requires_edit_core, send
from chat_moderation import MESSAGES_MODERATE, requires_moderation
from chat_realtime import add_member, create_group, now, unit_of_work
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    ParticipantRole,
    direct_key,
)
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.participation import open_period
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = [requires_postgres, requires_edit_core, requires_moderation]

BASE = "/api/v1/chat/conversations"
PUBLISH_GENERAL = "chat.generalChannel.publish"
# Os campos da mensagem excluida (lista fechada, pesquisa R1).
DELETED_FIELDS = {"id", "conversationId", "seq", "author", "kind", "createdAt", "deletion"}
DAYS = 3 * 24 * 60 * 60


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


def _assert_removed(response: Any, sent: dict[str, Any]) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    payload = response.json()
    assert_openapi_schema(payload, "MessageEnvelope")
    data = payload["data"]
    # Quem remove nao e o autor: sem `clientMessageId`, e quem moderou nao aparece.
    assert set(data) == DELETED_FIELDS
    assert set(data["deletion"]) == {"by", "deletedAt"}
    assert data["deletion"]["by"] == "moderation"
    assert (data["id"], data["seq"]) == (sent["id"], sent["seq"])
    assert data["author"]["id"] == sent["author"]["id"]
    assert sent["body"] not in response.text
    return data


def _manual_channel(engine: Engine, owner: str, *members: str) -> str:
    at = now()
    with unit_of_work(engine)() as repos:
        conversation = repos.conversations.create(
            ConversationShape(ConversationType.CHANNEL, ChannelKind.MANUAL, name="Gerentes"),
            owner,
            at,
        )
        repos.conversations.open_participation(
            conversation.id,
            open_period(owner, at, role=ParticipantRole.OWNER, can_publish=True),
        )
        for member in members:
            repos.conversations.open_participation(
                conversation.id, open_period(member, at, can_publish=True)
            )
    return conversation.id


def _direct(engine: Engine, user_a: str, user_b: str) -> str:
    at = now()
    with unit_of_work(engine)() as repos:
        conversation = repos.conversations.create(
            ConversationShape(ConversationType.DIRECT, direct_key=direct_key(user_a, user_b)),
            user_a,
            at,
        )
        for user_id in (user_a, user_b):
            repos.conversations.open_participation(conversation.id, open_period(user_id, at))
    return conversation.id


def _sync(chat_app: ChatTestApp, user_id: str, property_id: str | None) -> None:
    """Colaborador ativo, lotado ou nao, com as participacoes nos canais automaticos."""

    chat_app.users.put(user_id, "active", property_id)
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        user_id,
        MemberState(MemberStatus.ACTIVE, property_id, datetime(2026, 12, 1, tzinfo=UTC)),
        None,
    )


def _automatic_channel(chat_app: ChatTestApp, user_id: str, kind: str) -> str:
    items = chat_app.client.get(BASE, headers=token(user_id)).json()["data"]["items"]
    return next(item["id"] for item in items if item.get("channelKind") == kind)


# --- Cenario 3.1: o dono remove -----------------------------------------------------------


def test_cenario_3_1_dono_do_grupo_remove_e_todos_veem_o_aviso(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    sent = send(chat_app, conversation_id, token("u-2"), "Conteudo indevido")

    response = delete(chat_app, conversation_id, sent["id"], "u-1")

    _assert_removed(response, sent)
    stored = _stored(clean_engine, sent["id"])
    # Exclusao logica (ADR-059, item 5): quem removeu fica so no banco e na auditoria.
    assert stored.body == "Conteudo indevido"
    assert (stored.deleted_by_user_id, stored.deletion_reason) == ("u-1", "moderation")
    for user_id in ("u-2", "u-3"):
        listed = chat_app.client.get(
            f"{BASE}/{conversation_id}/messages", headers=token(user_id)
        )
        assert listed.status_code == 200, listed.text
        [item] = listed.json()["data"]["items"]
        assert item["deletion"]["by"] == "moderation"
        assert "Conteudo indevido" not in listed.text


def test_cenario_3_1_dono_do_canal_manual_remove(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    channel_id = _manual_channel(clean_engine, "dono", "u-2")
    sent = send(chat_app, channel_id, token("u-2"), "Fora do assunto")

    _assert_removed(delete(chat_app, channel_id, sent["id"], "dono"), sent)


# --- Cenario 3.2: quem tem a permissao remove ---------------------------------------------


def test_cenario_3_2_permissao_remove_no_grupo_de_outro_dono_e_no_canal_manual(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    channel_id = _manual_channel(clean_engine, "u-1", "u-2", "u-3")

    for conversation_id in (group_id, channel_id):
        sent = send(chat_app, conversation_id, token("u-2"), "Conteudo indevido")
        response = delete(chat_app, conversation_id, sent["id"], token("u-3", MESSAGES_MODERATE))
        _assert_removed(response, sent)
        stored = _stored(clean_engine, sent["id"])
        assert (stored.deleted_by_user_id, stored.deletion_reason) == ("u-3", "moderation")


def test_cenario_3_2_permissao_remove_no_canal_geral_e_no_da_propriedade(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.structure.put_property("p-1")
    for user_id in ("u-1", "u-2"):
        _sync(chat_app, user_id, "p-1")
    general_id = _automatic_channel(chat_app, "u-1", "general")
    property_id = _automatic_channel(chat_app, "u-1", "property")

    for conversation_id in (general_id, property_id):
        sent = send(chat_app, conversation_id, token("u-1", PUBLISH_GENERAL), "Aviso indevido")
        response = delete(chat_app, conversation_id, sent["id"], token("u-2", MESSAGES_MODERATE))
        _assert_removed(response, sent)


# --- Cenario 3.3: participante comum recusado ---------------------------------------------


def test_cenario_3_3_participante_comum_recebe_403_com_a_permissao_exigida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.structure.put_property("p-1")
    for user_id in ("u-1", "u-2", "u-3"):
        _sync(chat_app, user_id, "p-1")
    conversations = [
        create_group(clean_engine, "u-1", "u-2", "u-3"),
        _manual_channel(clean_engine, "u-1", "u-2", "u-3"),
        _automatic_channel(chat_app, "u-2", "general"),
        _automatic_channel(chat_app, "u-2", "property"),
    ]

    for conversation_id in conversations:
        sent = send(chat_app, conversation_id, token("u-2", PUBLISH_GENERAL), "Bom dia")
        # Outras permissoes do Chat nao valem como moderacao (ADR-063, item 1).
        response = delete(
            chat_app,
            conversation_id,
            sent["id"],
            token("u-3", PUBLISH_GENERAL, "chat.channels.manage"),
        )
        error = _assert_error(response, 403, "FORBIDDEN")
        assert error["details"]["requiredPermission"] == MESSAGES_MODERATE
        assert _stored(clean_engine, sent["id"]).deleted_at is None


# --- Cenario 3.4: conversa 1 pra 1 ---------------------------------------------------------


def test_cenario_3_4_conversa_1_pra_1_responde_409_mesmo_com_a_permissao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    conversation_id = _direct(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    for headers in (token("u-2"), token("u-2", MESSAGES_MODERATE)):
        _assert_error(
            delete(chat_app, conversation_id, sent["id"], headers),
            409,
            "CONVERSATION_ACTION_NOT_ALLOWED",
        )
    assert _stored(clean_engine, sent["id"]).deleted_at is None


# --- Cenario 3.6: a qualquer tempo ---------------------------------------------------------


def test_cenario_3_6_moderacao_remove_mensagem_de_dias_antes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-2"), "Conteudo indevido")
    backdate(clean_engine, sent["id"], DAYS)

    _assert_removed(delete(chat_app, conversation_id, sent["id"], "u-1"), sent)


def test_n4_a_propria_mensagem_do_dono_depois_do_prazo_continua_recusada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    # ADR-063, item 3: a propria mensagem segue a regra do autor, com prazo.
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    backdate(clean_engine, sent["id"], DAYS)

    _assert_error(
        delete(chat_app, conversation_id, sent["id"], token("u-1", MESSAGES_MODERATE)),
        409,
        "MESSAGE_WINDOW_EXPIRED",
    )


# --- Participacao de quem modera (ADR-063, item 5) -----------------------------------------


def test_mensagem_anterior_a_entrada_de_quem_modera_responde_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-2"), "Antes da entrada")
    add_member(clean_engine, conversation_id, "u-3")

    _assert_error(
        delete(chat_app, conversation_id, sent["id"], token("u-3", MESSAGES_MODERATE)),
        404,
        "MESSAGE_NOT_FOUND",
    )
    assert _stored(clean_engine, sent["id"]).deleted_at is None


def test_a_permissao_nao_da_acesso_a_conversa_de_que_nao_participa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-9"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-2"), "Bom dia")

    _assert_error(
        delete(chat_app, conversation_id, sent["id"], token("u-9", MESSAGES_MODERATE)),
        404,
        "CONVERSATION_NOT_FOUND",
    )


# --- viewer.canModerateMessages ------------------------------------------------------------


def _viewer_in_detail_and_list(
    chat_app: ChatTestApp, conversation_id: str, headers: dict[str, str]
) -> tuple[dict[str, Any], dict[str, Any]]:
    detail = chat_app.client.get(f"{BASE}/{conversation_id}", headers=headers)
    assert detail.status_code == 200, detail.text
    assert_openapi_schema(detail.json(), "ConversationEnvelope")
    listed = chat_app.client.get(BASE, headers=headers)
    assert listed.status_code == 200, listed.text
    [item] = [i for i in listed.json()["data"]["items"] if i["id"] == conversation_id]
    assert_openapi_schema(item, "ConversationSummary")
    return detail.json()["data"]["viewer"], item["viewer"]


def test_viewer_can_moderate_messages_no_detalhe_e_na_lista(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "u-1", "u-2")
    direct_id = _direct(clean_engine, "u-1", "u-2")
    # A 1 pra 1 so aparece na lista de quem nao criou depois da primeira mensagem.
    send(chat_app, direct_id, token("u-1"))

    expected = [
        (group_id, token("u-1"), True),
        (group_id, token("u-2"), False),
        (group_id, token("u-2", MESSAGES_MODERATE), True),
        (direct_id, token("u-1", MESSAGES_MODERATE), False),
        (direct_id, token("u-2", MESSAGES_MODERATE), False),
    ]
    for conversation_id, headers, can_moderate in expected:
        for viewer in _viewer_in_detail_and_list(chat_app, conversation_id, headers):
            assert viewer["canModerateMessages"] is can_moderate
