"""Teste de seguranca por periodo (SPEC-026, T033; T7 do mapa; SC-004).

Para as tres leituras da conversa (`getConversation`, `listConversationMessages` e
`listConversationHistory`) e cada modo de paginacao, ninguem le o que aconteceu fora dos
proprios periodos de participacao (ADR-042, item 6; DEC-017 q2 e q3):

- quem nunca participou recebe 404, igual a conversa inexistente (cenario 2.5);
- o periodo encerrado mostra ate o `left_seq` e nada depois, mesmo com `afterSeq` e
  `aroundSeq` apontando para depois da saida (cenario 2.2);
- dois periodos com intervalo nao mostram o intervalo;
- quem entra depois de mensagens antigas nao as ve, inclusive no canal da propriedade na
  ativacao e na transferencia por `syncChatMember` (cenario 2.1, DEC-017 q3);
- quem saiu recebe `lastSeq` e `lastMessage` recortados e `hasUnread` falso;
- `sendMessage`, `markConversationRead` e `listConversationParticipants` continuam 404 para
  quem saiu.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import assert_messages_response, list_messages, seed_messages
from chat_realtime import now, unit_of_work
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"
MISSING = "00000000-0000-4000-8000-00000000ffff"

# Os quatro modos de R2, com pontos antes, dentro e depois dos periodos.
MODES: list[dict[str, int]] = [
    {},
    {"afterSeq": 0},
    {"afterSeq": 3},
    {"afterSeq": 5},
    {"afterSeq": 7},
    {"afterSeq": 50},
    {"beforeSeq": 1},
    {"beforeSeq": 4},
    {"beforeSeq": 8},
    {"beforeSeq": 50},
    {"aroundSeq": 1},
    {"aroundSeq": 5},
    {"aroundSeq": 6},
    {"aroundSeq": 8},
    {"aroundSeq": 12},
    {"aroundSeq": 50},
]
SMALL_LIMITS = [None, 1, 2]


def _group(chat_app: ChatTestApp, *members: str) -> str:
    for user_id in ("dono", *members, "u-fora", "u-novo"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": list(members)},
        headers=token("dono"),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _remove(chat_app: ChatTestApp, group_id: str, target: str) -> None:
    response = chat_app.client.delete(
        f"{BASE}/{group_id}/participants/{target}", headers=token("dono")
    )
    assert response.status_code == 204, response.text


def _add(chat_app: ChatTestApp, group_id: str, target: str) -> None:
    response = chat_app.client.post(
        f"{BASE}/{group_id}/participants", json={"userIds": [target]}, headers=token("dono")
    )
    assert response.status_code in (200, 201, 204), response.text


def _seqs(chat_app: ChatTestApp, conversation_id: str, user_id: str, **params: Any) -> Any:
    response = list_messages(chat_app, conversation_id, user_id, **params)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert_messages_response(payload)
    return payload["data"]


def _all_visible(
    chat_app: ChatTestApp, conversation_id: str, user_id: str, visible: set[int]
) -> None:
    """Nenhum modo, ponto ou tamanho devolve `seq` fora de `visible`, e os `hasMore*` so
    dizem sim quando ha mensagem visivel do lado pedido."""

    for params in MODES:
        for limit in SMALL_LIMITS:
            query = dict(params) if limit is None else {**params, "limit": limit}
            data = _seqs(chat_app, conversation_id, user_id, **query)
            seqs = [item["seq"] for item in data["items"]]
            assert set(seqs) <= visible, (query, seqs)
            assert seqs == sorted(seqs)
            if seqs:
                assert data["hasMoreBefore"] == any(s < seqs[0] for s in visible), query
                assert data["hasMoreAfter"] == any(s > seqs[-1] for s in visible), query
            elif "afterSeq" in params:
                assert data["hasMoreAfter"] == any(s > params["afterSeq"] for s in visible)
            elif "beforeSeq" in params:
                assert data["hasMoreBefore"] == any(s < params["beforeSeq"] for s in visible)
            elif "aroundSeq" in params:
                # Com `items` vazio, os dois lados contam a partir do ponto (data-model.md).
                point = params["aroundSeq"]
                assert data["hasMoreBefore"] == any(s < point for s in visible), query
                assert data["hasMoreAfter"] == any(s >= point for s in visible), query


def _detail(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(f"{BASE}/{conversation_id}", headers=token(user_id))
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert_openapi_schema(data, "Conversation")
    return data


def _history(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> list[dict[str, Any]]:
    response = chat_app.client.get(f"{BASE}/{conversation_id}/history", headers=token(user_id))
    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    for item in items:
        assert_openapi_schema(item, "HistoryItem")
    return items


def _assert_not_found(response: Any) -> None:
    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"


# Cenario 2.5: quem nunca participou


@pytest.mark.parametrize("params", MODES[:1] + MODES[1::4])
def test_cenario_2_5_quem_nunca_participou_recebe_404_nas_tres_leituras(
    chat_app: ChatTestApp, clean_engine: Engine, params: dict[str, int]
) -> None:
    group_id = _group(chat_app, "u-2")
    seed_messages(clean_engine, group_id, "dono", 5)

    for conversation_id in (group_id, MISSING):
        _assert_not_found(list_messages(chat_app, conversation_id, "u-fora", **params))
        _assert_not_found(
            chat_app.client.get(f"{BASE}/{conversation_id}", headers=token("u-fora"))
        )
        _assert_not_found(
            chat_app.client.get(f"{BASE}/{conversation_id}/history", headers=token("u-fora"))
        )
    # A resposta de quem nunca participou e a mesma da conversa inexistente.
    assert (
        chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-fora")).json()
        == chat_app.client.get(f"{BASE}/{MISSING}", headers=token("u-fora")).json()
    )


# Cenario 2.2: periodo encerrado


def test_cenario_2_2_periodo_encerrado_mostra_ate_a_saida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 5)
    _remove(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 7)  # seq 6 a 12, depois da remocao
    _add(chat_app, group_id, "u-novo")

    _all_visible(chat_app, group_id, "u-3", {1, 2, 3, 4, 5})
    # Pontos depois da saida nao revelam nada.
    for params in ({"afterSeq": 5}, {"afterSeq": 9}, {"aroundSeq": 9}, {"beforeSeq": 12}):
        data = _seqs(chat_app, group_id, "u-3", **params)
        assert all(item["seq"] <= 5 for item in data["items"])
        assert data["hasMoreAfter"] is False

    detail = _detail(chat_app, group_id, "u-3")
    assert detail["lastSeq"] == 5
    assert detail["lastMessage"]["seq"] == 5
    assert detail["hasUnread"] is False
    assert detail["viewer"]["leftReason"] == "removed"
    assert "lastReadSeq" not in detail["viewer"]
    # O que aconteceu depois da saida nao aparece no historico.
    history = _history(chat_app, group_id, "u-3")
    assert "u-novo" not in {item.get("subject", {}).get("id") for item in history}
    assert any(
        item["action"] == "participantRemoved" and item["subject"]["id"] == "u-3"
        for item in history
    )


def test_cenario_2_2_quem_saiu_nao_escreve_nem_marca_leitura_nem_lista_participantes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)
    response = chat_app.client.post(f"{BASE}/{group_id}/leave", headers=token("u-3"))
    assert response.status_code == 204, response.text

    _assert_not_found(
        chat_app.client.post(
            f"{BASE}/{group_id}/messages",
            json={"clientMessageId": str(uuid.uuid4()), "body": "depois da saida"},
            headers=token("u-3"),
        )
    )
    _assert_not_found(
        chat_app.client.post(
            f"{BASE}/{group_id}/read", json={"lastReadSeq": 2}, headers=token("u-3")
        )
    )
    _assert_not_found(
        chat_app.client.get(f"{BASE}/{group_id}/participants", headers=token("u-3"))
    )
    # As tres leituras continuam.
    assert _detail(chat_app, group_id, "u-3")["viewer"]["leftReason"] == "left"
    assert [m["seq"] for m in _seqs(chat_app, group_id, "u-3")["items"]] == [1, 2]
    assert _history(chat_app, group_id, "u-3")


# Dois periodos com intervalo


def test_dois_periodos_com_intervalo_nao_mostram_o_intervalo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 5)  # 1 a 5: primeiro periodo
    _remove(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 5)  # 6 a 10: intervalo
    _add(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)  # 11 e 12: segundo periodo

    _all_visible(chat_app, group_id, "u-3", {1, 2, 3, 4, 5, 11, 12})
    data = _seqs(chat_app, group_id, "u-3", aroundSeq=8)
    assert [m["seq"] for m in data["items"]] == [1, 2, 3, 4, 5, 11, 12]

    # De volta, participa de novo: a conversa segue a regra de quem participa.
    detail = _detail(chat_app, group_id, "u-3")
    assert "leftAt" not in detail["viewer"]
    assert detail["lastSeq"] == 12 and detail["lastMessage"]["seq"] == 12


def test_quem_saiu_duas_vezes_ve_os_dois_periodos_e_o_ultimo_fim(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 3)  # 1 a 3
    _remove(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 3)  # 4 a 6: intervalo
    _add(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)  # 7 e 8
    _remove(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 4)  # 9 a 12, depois da segunda saida

    _all_visible(chat_app, group_id, "u-3", {1, 2, 3, 7, 8})
    detail = _detail(chat_app, group_id, "u-3")
    assert detail["lastSeq"] == 8 and detail["lastMessage"]["seq"] == 8
    assert detail["hasUnread"] is False


def test_saida_sem_mensagem_no_ultimo_periodo_usa_a_ultima_visivel_do_anterior(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 3)
    _remove(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)
    _add(chat_app, group_id, "u-3")
    _remove(chat_app, group_id, "u-3")  # segundo periodo sem mensagem
    seed_messages(clean_engine, group_id, "dono", 2)

    _all_visible(chat_app, group_id, "u-3", {1, 2, 3})
    detail = _detail(chat_app, group_id, "u-3")
    # `lastSeq` e o `left_seq` do ultimo periodo; a previa, a ultima mensagem visivel.
    assert detail["lastSeq"] == 5
    assert detail["lastMessage"]["seq"] == 3


# Cenario 2.1: entrada depois de mensagens antigas


def test_cenario_2_1_quem_entra_depois_nao_ve_as_anteriores(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "u-2")
    seed_messages(clean_engine, group_id, "dono", 5)
    _add(chat_app, group_id, "u-novo")
    seed_messages(clean_engine, group_id, "dono", 3)  # 6 a 8

    _all_visible(chat_app, group_id, "u-novo", {6, 7, 8})
    history = _history(chat_app, group_id, "u-novo")
    assert "conversationCreated" not in {item["action"] for item in history}


def _sync(chat_app: ChatTestApp, user_id: str, property_id: str) -> None:
    chat_app.users.put(user_id, "active", property_id)
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        user_id, MemberState(MemberStatus.ACTIVE, property_id, now()), None
    )


def _property_channel(clean_engine: Engine, property_id: str) -> str:
    with unit_of_work(clean_engine)() as repos:
        channel = repos.conversations.get_property_channel(property_id)
    assert channel is not None
    return channel.id


def test_cenario_2_1_canal_da_propriedade_na_ativacao_e_na_transferencia(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.structure.put_property("p-1")
    chat_app.structure.put_property("p-2")
    _sync(chat_app, "u-a", "p-1")
    _sync(chat_app, "u-b", "p-2")
    channel_1 = _property_channel(clean_engine, "p-1")
    channel_2 = _property_channel(clean_engine, "p-2")
    seed_messages(clean_engine, channel_1, "u-a", 4)  # 1 a 4 no canal da p-1
    seed_messages(clean_engine, channel_2, "u-b", 3)  # 1 a 3 no canal da p-2

    # Ativacao: u-c entra no canal da p-1 sem ver as 4 anteriores.
    _sync(chat_app, "u-c", "p-1")
    seed_messages(clean_engine, channel_1, "u-a", 2)  # 5 e 6
    _all_visible(chat_app, channel_1, "u-c", {5, 6})

    # Transferencia: u-c sai da p-1 e entra na p-2 sem ver as 3 anteriores de la.
    _sync(chat_app, "u-c", "p-2")
    seed_messages(clean_engine, channel_1, "u-a", 2)  # 7 e 8, depois da transferencia
    seed_messages(clean_engine, channel_2, "u-b", 1)  # 4
    _all_visible(chat_app, channel_1, "u-c", {5, 6})
    _all_visible(chat_app, channel_2, "u-c", {4})

    old = _detail(chat_app, channel_1, "u-c")
    assert old["viewer"]["leftReason"] == "transferred"
    assert old["viewer"]["canPublish"] is False
    assert old["lastSeq"] == 6 and old["lastMessage"]["seq"] == 6
    assert old["hasUnread"] is False
