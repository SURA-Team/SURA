"""Repositorio das mensagens no PostgreSQL (SPEC-024, T017, T013 e T021).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid

import pytest
from chat_database import requires_postgres
from chat_realtime import add_member, create_group, unit_of_work
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from chat_api.domain.message_window import WindowMode
from chat_api.domain.participation import SeqRange, visible_ranges

pytestmark = requires_postgres


def _append(engine: Engine, conversation_id: str, author: str, body: str = "oi", client_id=None):
    with unit_of_work(engine)() as repos:
        return repos.messages.append(conversation_id, author, client_id or str(uuid.uuid4()), body)


def _conversation_row(engine: Engine, conversation_id: str):
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT last_seq, last_message_at, last_activity_at FROM conversations"
                " WHERE id = :id"
            ),
            {"id": conversation_id},
        ).one()


def test_gravacao_da_o_proximo_seq_e_atualiza_a_conversa(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")

    first, created_first = _append(clean_engine, conversation_id, "user-1", "primeira")
    second, created_second = _append(clean_engine, conversation_id, "user-2", "segunda")

    assert (created_first, created_second) == (True, True)
    assert (first.seq, second.seq) == (1, 2)
    assert second.created_at >= first.created_at
    row = _conversation_row(clean_engine, conversation_id)
    assert row.last_seq == 2
    assert row.last_message_at == second.created_at
    assert row.last_activity_at == second.created_at


def test_mesmo_client_message_id_devolve_a_gravada_sem_gastar_seq(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    client_id = str(uuid.uuid4())

    saved, created = _append(clean_engine, conversation_id, "user-1", "oi", client_id)
    again, created_again = _append(clean_engine, conversation_id, "user-1", "oi", client_id)

    assert created and not created_again
    assert again == saved
    assert _conversation_row(clean_engine, conversation_id).last_seq == 1


def test_indices_unicos_e_check_do_texto_valem_no_banco(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    saved, _ = _append(clean_engine, conversation_id, "user-1")
    insert = text(
        "INSERT INTO messages (id, conversation_id, seq, author_user_id, client_message_id,"
        " body, created_at) VALUES (:id, :cid, :seq, :author, :client, :body, now())"
    )
    base = {"cid": conversation_id, "author": "user-2", "body": "x"}

    cases = [
        # (conversation_id, seq) repetido
        {**base, "seq": saved.seq, "client": str(uuid.uuid4())},
        # (author_user_id, client_message_id) repetido
        {**base, "seq": 99, "author": "user-1", "client": saved.client_message_id},
        # texto vazio e texto com 4.001 caracteres
        {**base, "seq": 100, "client": str(uuid.uuid4()), "body": ""},
        {**base, "seq": 101, "client": str(uuid.uuid4()), "body": "a" * 4001},
    ]
    for params in cases:
        with pytest.raises(IntegrityError), clean_engine.begin() as connection:
            connection.execute(insert, {"id": str(uuid.uuid4()), **params})


def test_lista_as_mais_recentes_e_as_depois_de_after_seq(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    for index in range(5):
        _append(clean_engine, conversation_id, "user-1", f"m{index + 1}")
    todas = [SeqRange(0)]

    with unit_of_work(clean_engine)() as repos:
        latest = repos.messages.list_window(conversation_id, todas, WindowMode.LATEST, None, 3)
        after = repos.messages.list_window(conversation_id, todas, WindowMode.AFTER, 1, 3)
        tail = repos.messages.list_window(conversation_id, todas, WindowMode.AFTER, 4, 3)

    assert [m.seq for m in latest.items] == [3, 4, 5] and latest.has_more
    assert [m.seq for m in after.items] == [2, 3, 4] and after.has_more
    assert [m.seq for m in tail.items] == [5] and not tail.has_more


def test_quem_entra_so_ve_dali_em_diante(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    _append(clean_engine, conversation_id, "user-1", "antes")
    _append(clean_engine, conversation_id, "user-1", "antes 2")
    add_member(clean_engine, conversation_id, "user-3")
    _append(clean_engine, conversation_id, "user-1", "depois")

    with unit_of_work(clean_engine)() as repos:
        period = repos.conversations.get_current_participation(conversation_id, "user-3")
        assert period is not None
        # A entrada grava o `last_seq` da conversa naquele momento (DEC-017 q3).
        assert period.last_read_seq == 2
        # E o mesmo valor como limite de entrada do periodo (SPEC-026, R1).
        assert period.joined_seq == 2
        ranges = visible_ranges([period])
        page = repos.messages.list_window(
            conversation_id, ranges, WindowMode.LATEST, None, 50
        )
        facts = repos.messages.facts_for(
            "user-3", [(conversation_id, ranges, period.last_read_seq)]
        )

    assert [m.body for m in page.items] == ["depois"]
    assert facts[conversation_id].last_message is not None
    assert facts[conversation_id].last_message.body == "depois"
    assert facts[conversation_id].has_unread


def test_nao_lida_e_so_de_outro_autor_acima_do_ultimo_visto(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    empty = create_group(clean_engine, "user-2", "user-1", name="Vazio")
    _append(clean_engine, conversation_id, "user-2", "minha")
    todas = [SeqRange(0)]

    with unit_of_work(clean_engine)() as repos:
        facts = repos.messages.facts_for(
            "user-2", [(conversation_id, todas, 0), (empty, todas, 0)]
        )
        facts_other = repos.messages.facts_for("user-1", [(conversation_id, todas, 0)])

    assert not facts[conversation_id].has_unread
    assert facts[empty].last_message is None and not facts[empty].has_unread
    assert facts_other[conversation_id].has_unread


def test_ultimo_visto_so_avanca_e_para_no_last_seq(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    for _ in range(3):
        _append(clean_engine, conversation_id, "user-1")

    def read_seq() -> int:
        with unit_of_work(clean_engine)() as repos:
            period = repos.conversations.get_current_participation(conversation_id, "user-2")
            assert period is not None
            return period.last_read_seq

    with unit_of_work(clean_engine)() as repos:
        repos.messages.advance_read(conversation_id, "user-2", 2)
    assert read_seq() == 2
    with unit_of_work(clean_engine)() as repos:
        repos.messages.advance_read(conversation_id, "user-2", 1)
    assert read_seq() == 2
    with unit_of_work(clean_engine)() as repos:
        repos.messages.advance_read(conversation_id, "user-2", 99)
    assert read_seq() == 3
