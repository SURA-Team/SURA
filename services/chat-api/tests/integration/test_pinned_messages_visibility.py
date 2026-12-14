"""Quem ve cada fixada (SPEC-034, T021; N3, DEC-017 q3; pesquisa R4; caso de borda).

- O participante que entrou depois da mensagem fixada nao a recebe em `pinnedMessages`
  nem no evento `conversation.pinnedMessagesUpdated`, e o limite de 3 conta a fixada
  mesmo assim.
- O dono do grupo sai e as fixadas continuam; o novo dono as desafixa.
- Com 3 vigentes, quem fixa e nao ve ao menos uma substitui a mais antiga (por hora da
  fixacao) das que nao ve; quem ve as 3 recebe 409 (decisao da Tech Lead de 2026-12-14).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import BASE, assert_error, pin, pinned_ids, pinned_rows, send, unpin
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


def _newcomer_takes_over(chat_app: ChatTestApp, group_id: str) -> None:
    """O dono sai e passa o grupo a `u-novo`, que entrou depois das fixadas antigas."""

    left = chat_app.client.post(
        f"{BASE}/{group_id}/leave", json={"newOwnerId": "u-novo"}, headers=token("dono")
    )
    assert left.status_code == 204, left.text


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("dono", "u-2", "u-novo"):
        chat_app.users.put(user_id)
    return create_group(engine, "dono", "u-2")


def test_entrou_depois_com_tres_que_nao_ve_a_nova_substitui_a_fixada_ha_mais_tempo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    old = [send(chat_app, group_id, "u-2", body=f"Antiga {n}")["id"] for n in range(3)]
    # A ordem da fixacao difere da ordem das mensagens: sai a fixada ha mais tempo.
    for message_id in (old[1], old[0], old[2]):
        assert pin(chat_app, group_id, message_id, "dono").status_code == 200
    add_member(clean_engine, group_id, "u-novo")
    _newcomer_takes_over(chat_app, group_id)
    new = send(chat_app, group_id, "u-novo", body="Nova")["id"]

    response = pin(chat_app, group_id, new, "u-novo")

    assert response.status_code == 200, response.text
    assert [item["message"]["id"] for item in response.json()["data"]["items"]] == [new]
    assert pinned_ids(chat_app, group_id, "u-2") == [new, old[2], old[0]]
    assert pinned_rows(clean_engine) == 3


def test_ve_so_parte_das_fixadas_sai_a_mais_antiga_das_que_nao_ve(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    old = [send(chat_app, group_id, "u-2", body=f"Antiga {n}")["id"] for n in range(2)]
    for message_id in (old[1], old[0]):
        assert pin(chat_app, group_id, message_id, "dono").status_code == 200
    add_member(clean_engine, group_id, "u-novo")
    seen = send(chat_app, group_id, "u-2", body="Vista")["id"]
    assert pin(chat_app, group_id, seen, "dono").status_code == 200
    _newcomer_takes_over(chat_app, group_id)
    new = send(chat_app, group_id, "u-novo", body="Nova")["id"]

    response = pin(chat_app, group_id, new, "u-novo")

    assert response.status_code == 200, response.text
    assert pinned_ids(chat_app, group_id, "u-novo") == [new, seen]
    assert pinned_ids(chat_app, group_id, "u-2") == [new, seen, old[0]]


def test_quem_ve_as_tres_recebe_409_e_nada_muda(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    add_member(clean_engine, group_id, "u-novo")
    _newcomer_takes_over(chat_app, group_id)
    ids = [send(chat_app, group_id, "u-2", body=f"Vista {n}")["id"] for n in range(4)]
    for message_id in ids[:3]:
        assert pin(chat_app, group_id, message_id, "u-novo").status_code == 200

    assert_error(pin(chat_app, group_id, ids[3], "u-novo"), 409, "PINNED_MESSAGES_LIMIT_REACHED")
    assert set(pinned_ids(chat_app, group_id, "u-novo")) == set(ids[:3])
