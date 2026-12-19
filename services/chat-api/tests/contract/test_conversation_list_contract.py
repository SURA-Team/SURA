"""Contrato de `listConversations` e `getConversation` nos canais automaticos (T034).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.conversation import ConversationShape, ConversationType
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.participation import open_period
from chat_api.infrastructure.postgres_conversation_repository import (
    PostgresConversationRepository,
)
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"
PUBLISH_GENERAL = "chat.generalChannel.publish"
SUMMARY_KEYS = {
    "id", "type", "channelKind", "name", "counterpart", "property", "readOnly",
    "lastActivityAt", "viewer",
    # SPEC-024: ultima mensagem, ultimo `seq` e marca de nao lida.
    "lastMessage", "lastSeq", "hasUnread",
    # SPEC-028: contador de nao lidas e silencio.
    "unreadCount", "mute",
}
# SPEC-034: `pinnedMessages` no detalhe e `canPinMessages` no viewer.
DETAIL_KEYS = SUMMARY_KEYS | {"createdAt", "participantsCount", "owner", "pinnedMessages"}
# `joinedAt` e `lastReadSeq` desde a SPEC-026 (T026); `canModerateMessages` desde a SPEC-031.
VIEWER_KEYS = {
    "role",
    "canPublish",
    "canManageParticipants",
    "canLeave",
    "canModerateMessages",
    "canPinMessages",
    "joinedAt",
    "lastReadSeq",
}
ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def _sync(chat_app: ChatTestApp, user_id: str, property_id: str | None) -> None:
    chat_app.users.put(user_id, "active", property_id)
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        user_id,
        MemberState(MemberStatus.ACTIVE, property_id, datetime(2026, 12, 1, tzinfo=UTC)),
        None,
    )


def _list(chat_app: ChatTestApp, user_id: str, *permissions: str, **params: Any) -> Any:
    response = chat_app.client.get(LIST, params=params, headers=token(user_id, *permissions))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["success"] is True
    assert set(body["data"]) == {"items", "nextCursor"}
    for item in body["data"]["items"]:
        assert set(item) <= SUMMARY_KEYS
        # SPEC-025 (decisao D10): o aviso de quem enviou, so quando o colega nao aceitou.
        assert set(item["viewer"]) - {"awaitingCounterpartAcceptance"} == VIEWER_KEYS
        assert ISO_UTC.match(item["lastActivityAt"])
    return body["data"]


def _by_kind(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {item.get("channelKind", item["type"]): item for item in items}


def test_cenario_2_1_geral_e_canal_da_propriedade_na_lista(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1")
    _sync(chat_app, "u-1", "p-1")

    data = _list(chat_app, "u-1")
    items = _by_kind(data["items"])

    assert set(items) == {"general", "property"}
    assert items["general"]["type"] == "channel"
    assert "property" not in items["general"] and "name" not in items["general"]
    assert items["property"]["property"] == {"id": "p-1", "name": "Hotel p-1", "status": "active"}
    assert data["nextCursor"] is None


def test_cenario_2_6_geral_sem_permissao_nao_publica(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "u-1", None)
    general = _by_kind(_list(chat_app, "u-1")["items"])["general"]
    assert general["viewer"].items() >= {
        "role": "member",
        "canPublish": False,
        "canManageParticipants": False,
        "canLeave": False,
        "canModerateMessages": False,
        "canPinMessages": False,
    }.items()
    assert general["readOnly"] is False


def test_cenario_2_7_geral_com_permissao_publica(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "u-1", None)
    general = _by_kind(_list(chat_app, "u-1", PUBLISH_GENERAL)["items"])["general"]
    assert general["viewer"]["canPublish"] is True


def test_cenario_2_8_canal_da_propriedade_todo_lotado_publica(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1")
    _sync(chat_app, "u-1", "p-1")
    channel = _by_kind(_list(chat_app, "u-1")["items"])["property"]
    assert channel["viewer"]["canPublish"] is True
    assert channel["viewer"]["canLeave"] is False
    assert channel["readOnly"] is False


def test_caso_de_borda_propriedade_inativa_fica_so_leitura(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1", status="inactive")
    _sync(chat_app, "u-1", "p-1")
    channel = _by_kind(_list(chat_app, "u-1")["items"])["property"]
    assert channel["readOnly"] is True
    assert channel["property"]["status"] == "inactive"
    assert channel["viewer"]["canPublish"] is False


def test_sem_estrutura_o_canal_sai_sem_nome_e_situacao(chat_app: ChatTestApp) -> None:
    chat_app.structure.down = True
    _sync(chat_app, "u-1", "p-1")
    channel = _by_kind(_list(chat_app, "u-1")["items"])["property"]
    assert channel["property"] == {"id": "p-1"}
    assert channel["readOnly"] is False


def _groups(chat_app: ChatTestApp, user_id: str, count: int) -> None:
    """Grupos de que o colaborador participa, com atividades em horas diferentes.

    As horas contam a partir de amanhã, e não de uma data fixa: os grupos ficam
    sempre mais recentes que o canal geral, criado na hora em que o teste roda.
    """

    base = datetime.now(UTC) + timedelta(days=1)
    with chat_app.session_factory.begin() as session:
        repository = PostgresConversationRepository(session)
        for offset in range(count):
            at = base + timedelta(hours=offset)
            group = repository.create(
                ConversationShape(ConversationType.GROUP, name=f"Grupo {offset}"),
                created_by="outro",
                at=at,
            )
            repository.open_participation(group.id, open_period(user_id, at))


def test_ordem_por_atividade_e_paginacao_por_cursor(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "u-1", None)
    _groups(chat_app, "u-1", 4)

    first = _list(chat_app, "u-1", limit=2)
    second = _list(chat_app, "u-1", limit=2, cursor=first["nextCursor"])
    third = _list(chat_app, "u-1", limit=2, cursor=second["nextCursor"])

    items = first["items"] + second["items"] + third["items"]
    ids = [item["id"] for item in items]
    activity = [item["lastActivityAt"] for item in items]
    assert len(ids) == len(set(ids)) == 5
    assert activity == sorted(activity, reverse=True)
    assert [item["name"] for item in items[:4]] == ["Grupo 3", "Grupo 2", "Grupo 1", "Grupo 0"]
    assert first["nextCursor"] and second["nextCursor"]
    assert third["nextCursor"] is None


@pytest.mark.parametrize("cursor", ["nao-e-cursor", "e30", "x" * 513])
def test_cursor_invalido_responde_400(chat_app: ChatTestApp, cursor: str) -> None:
    _sync(chat_app, "u-1", None)
    response = chat_app.client.get(LIST, params={"cursor": cursor}, headers=token("u-1"))
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "cursor"
    assert cursor not in response.text


def test_cursor_de_outro_limit_responde_400(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "u-1", None)
    _groups(chat_app, "u-1", 2)
    cursor = _list(chat_app, "u-1", limit=1)["nextCursor"]
    response = chat_app.client.get(
        LIST, params={"cursor": cursor, "limit": 2}, headers=token("u-1")
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "cursor"


@pytest.mark.parametrize("limit", ["0", "101", "abc"])
def test_limit_fora_da_faixa_responde_400(chat_app: ChatTestApp, limit: str) -> None:
    response = chat_app.client.get(LIST, params={"limit": limit}, headers=token("u-1"))
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "limit"


def test_colaborador_que_nao_esta_ativo_recebe_lista_vazia(chat_app: ChatTestApp) -> None:
    chat_app.users.put("convidado", "invited")
    assert _list(chat_app, "convidado") == {"items": [], "nextCursor": None}
    assert _list(chat_app, "nao-existe") == {"items": [], "nextCursor": None}


# getConversation


def test_detalhe_do_canal_da_propriedade(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1")
    _sync(chat_app, "u-1", "p-1")
    _sync(chat_app, "u-2", "p-1")
    channel_id = _by_kind(_list(chat_app, "u-1")["items"])["property"]["id"]

    response = chat_app.client.get(f"{LIST}/{channel_id}", headers=token("u-1"))

    assert response.status_code == 200
    data = response.json()["data"]
    assert set(data) <= DETAIL_KEYS
    assert data["participantsCount"] == 2
    assert ISO_UTC.match(data["createdAt"])
    assert "owner" not in data
    assert data["viewer"]["canLeave"] is False


def test_quem_nao_participa_recebe_404_igual_a_inexistente(chat_app: ChatTestApp) -> None:
    _sync(chat_app, "u-1", "p-1")
    _sync(chat_app, "u-2", "p-2")
    channel_id = _by_kind(_list(chat_app, "u-1")["items"])["property"]["id"]

    other = chat_app.client.get(f"{LIST}/{channel_id}", headers=token("u-2"))
    missing = chat_app.client.get(
        f"{LIST}/00000000-0000-4000-8000-00000000ffff", headers=token("u-2")
    )
    opaque = chat_app.client.get(f"{LIST}/nao-e-uuid", headers=token("u-2"))

    for response in (other, missing, opaque):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
    assert other.json() == missing.json()


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    for url in (LIST, f"{LIST}/qualquer"):
        response = chat_app.client.get(url)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_nenhuma_chave_de_contato_na_resposta(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1")
    _sync(chat_app, "u-1", "p-1")
    text_body = chat_app.client.get(LIST, headers=token("u-1")).text
    for key in ('"email"', '"phone"', '"cpf"', '"address"'):
        assert key not in text_body


# Conversa 1 pra 1 na lista (T050, historia 1)


def _direct(chat_app: ChatTestApp) -> str:
    for user_id in ("u-1", "u-2"):
        _sync(chat_app, user_id, None)
    response = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def test_1_pra_1_traz_o_perfil_do_colega(chat_app: ChatTestApp) -> None:
    conversation_id = _direct(chat_app)
    [direct] = [i for i in _list(chat_app, "u-1")["items"] if i["id"] == conversation_id]

    assert direct["type"] == "direct"
    assert direct["counterpart"]["id"] == "u-2"
    assert set(direct["counterpart"]) <= {"id", "name", "status", "photoUrl", "jobTitle", "property"}
    assert direct["readOnly"] is False
    assert direct["viewer"]["canPublish"] is True and direct["viewer"]["canLeave"] is False


def test_1_pra_1_aparece_para_o_colega_so_depois_da_primeira_mensagem(
    chat_app: ChatTestApp,
) -> None:
    conversation_id = _direct(chat_app)
    assert conversation_id not in [i["id"] for i in _list(chat_app, "u-2")["items"]]

    # A SPEC-024 preenche `last_message_at` na primeira mensagem.
    with chat_app.session_factory.begin() as session:
        session.execute(
            text("UPDATE conversations SET last_message_at = now() WHERE id = :id"),
            {"id": conversation_id},
        )

    # SPEC-023: para o colega, a conversa nova fica em Solicitacoes ate o aceite.
    assert conversation_id not in [i["id"] for i in _list(chat_app, "u-2")["items"]]
    accepted = chat_app.client.post(
        f"/api/v1/chat/conversation-requests/{conversation_id}/accept", headers=token("u-2")
    )
    assert accepted.status_code == 204

    assert conversation_id in [i["id"] for i in _list(chat_app, "u-2")["items"]]


def test_cenario_1_4_colega_inativado_fica_inativo_e_so_leitura(chat_app: ChatTestApp) -> None:
    conversation_id = _direct(chat_app)
    chat_app.users.put("u-2", "inactive")

    [direct] = [i for i in _list(chat_app, "u-1")["items"] if i["id"] == conversation_id]

    assert direct["counterpart"]["status"] == "inactive"
    assert direct["readOnly"] is True
    assert direct["viewer"]["canPublish"] is False


def test_participantes_do_canal_geral_quem_consulta_ve_a_propria_publicacao(
    chat_app: ChatTestApp,
) -> None:
    """`canPublish` segue `viewer.canPublish` na linha de quem consulta (revisao do #159).

    As permissoes dos demais nao chegam ao Chat; no canal geral, eles saem sem publicar.
    """

    _sync(chat_app, "u-1", None)
    _sync(chat_app, "u-2", None)
    general = _by_kind(_list(chat_app, "u-1")["items"])["general"]["id"]

    response = chat_app.client.get(
        f"{LIST}/{general}/participants",
        headers=token("u-1", PUBLISH_GENERAL),
    )

    assert response.status_code == 200, response.text
    publica = {i["profile"]["id"]: i["canPublish"] for i in response.json()["data"]["items"]}
    assert publica == {"u-1": True, "u-2": False}


# A conversa em Solicitacoes fica fora de `listConversations` (SPEC-023, T023).


def test_solicitacao_fica_fora_da_lista_e_o_detalhe_traz_request_status(
    chat_app: ChatTestApp,
) -> None:
    conversation_id = _direct(chat_app)
    with chat_app.session_factory.begin() as session:
        session.execute(
            text("UPDATE conversations SET last_message_at = now() WHERE id = :id"),
            {"id": conversation_id},
        )

    assert conversation_id not in [i["id"] for i in _list(chat_app, "u-2")["items"]]
    detail = chat_app.client.get(
        f"/api/v1/chat/conversations/{conversation_id}", headers=token("u-2")
    )
    assert detail.status_code == 200
    assert detail.json()["data"]["viewer"]["requestStatus"] == "pending"
    for item in _list(chat_app, "u-1")["items"]:
        assert "requestStatus" not in item["viewer"]
