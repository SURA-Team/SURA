"""Quem ve cada fixada (SPEC-034, T021; N3, DEC-017 q3; pesquisa R4; caso de borda).

- O participante que entrou depois da mensagem fixada nao a recebe em `pinnedMessages`
  nem no evento `conversation.pinnedMessagesUpdated`, e o limite de 3 conta a fixada
  mesmo assim.
- O dono do grupo sai e as fixadas continuam; o novo dono as desafixa.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import BASE, assert_error, pin, pinned_ids, send, unpin
from chat_realtime import add_member, connect, create_group, receive_json_within
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_quem_entrou_depois_nao_ve_a_fixada_anterior_mas_o_limite_conta(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-novo"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    old = [send(chat_app, group_id, "u-2", body=f"Antiga {n}")["id"] for n in range(3)]
    for message_id in old:
        assert pin(chat_app, group_id, message_id, "dono").status_code == 200

    add_member(clean_engine, group_id, "u-novo")
    new = send(chat_app, group_id, "dono", body="Nova")["id"]

    assert pinned_ids(chat_app, group_id, "u-novo") == []
    assert len(pinned_ids(chat_app, group_id, "u-2")) == 3
    # As tres antigas, que o novo participante nao ve, contam no limite da conversa.
    assert_error(pin(chat_app, group_id, new, "dono"), 409, "PINNED_MESSAGES_LIMIT_REACHED")

    assert unpin(chat_app, group_id, old[0], "dono").status_code == 204
    response = pin(chat_app, group_id, new, "dono")

    assert response.status_code == 200
    assert pinned_ids(chat_app, group_id, "u-novo") == [new]
    assert set(pinned_ids(chat_app, group_id, "u-2")) == {new, old[1], old[2]}


def test_evento_leva_so_as_fixadas_que_o_destinatario_le(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-novo"):
        realtime_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    old = send(realtime_app, group_id, "u-2", body="Antiga")["id"]
    add_member(clean_engine, group_id, "u-novo")
    new = send(realtime_app, group_id, "dono", body="Nova")["id"]
    assert pin(realtime_app, group_id, old, "dono").status_code == 200

    with connect(realtime_app, "u-2") as member, connect(realtime_app, "u-novo") as newcomer:
        assert pin(realtime_app, group_id, new, "dono").status_code == 200

        for_member = receive_json_within(member)
        for_newcomer = receive_json_within(newcomer)

    assert for_member["type"] == "conversation.pinnedMessagesUpdated"
    assert [p["message"]["id"] for p in for_member["data"]["pinnedMessages"]] == [new, old]
    assert [p["message"]["id"] for p in for_newcomer["data"]["pinnedMessages"]] == [new]


def test_dono_sai_as_fixadas_continuam_e_o_novo_dono_desafixa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": ["u-2", "u-3"]},
        headers=token("dono"),
    ).json()["data"]["id"]
    message_id = send(chat_app, group_id, "u-2")["id"]
    assert pin(chat_app, group_id, message_id, "dono").status_code == 200

    left = chat_app.client.post(
        f"{BASE}/{group_id}/leave", json={"newOwnerId": "u-3"}, headers=token("dono")
    )

    assert left.status_code == 204
    assert pinned_ids(chat_app, group_id, "u-2") == [message_id]
    assert_error(
        unpin(chat_app, group_id, message_id, "u-2"), 409, "CONVERSATION_ACTION_NOT_ALLOWED"
    )
    assert unpin(chat_app, group_id, message_id, "u-3").status_code == 204
    assert pinned_ids(chat_app, group_id, "u-2") == []
