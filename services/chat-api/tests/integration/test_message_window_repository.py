"""Janela de mensagens no PostgreSQL, por faixas de `seq` (SPEC-026, T012; R1 e R2).

Conversa em que `user-2` tem dois periodos com um intervalo entre eles: ve as mensagens 1
a 3 e 7 a 9, nao as 4 a 6. Rodam com `CHAT_TEST_POSTGRES_URL` (veja
`tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid

import pytest
from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from sqlalchemy import Engine

from chat_api.domain.message_window import WindowMode
from chat_api.domain.participation import (
    LeftReason,
    SeqRange,
    open_period,
    visible_ranges,
)

pytestmark = requires_postgres


def _send(engine: Engine, conversation_id: str, count: int) -> None:
    for _ in range(count):
        with unit_of_work(engine)() as repos:
            repos.conversations.lock_conversation(conversation_id)
            repos.messages.append(conversation_id, "user-1", str(uuid.uuid4()), "oi")


def _two_periods(engine: Engine) -> tuple[str, tuple[SeqRange, ...]]:
    conversation_id = create_group(engine, "user-1", "user-2")
    _send(engine, conversation_id, 3)
    with unit_of_work(engine)() as repos:
        repos.conversations.lock_conversation(conversation_id)
        repos.conversations.close_participation(
            conversation_id, "user-2", now(), LeftReason.REMOVED, removed_by="user-1"
        )
    _send(engine, conversation_id, 3)
    with unit_of_work(engine)() as repos:
        repos.conversations.lock_conversation(conversation_id)
        repos.conversations.open_participation(conversation_id, open_period("user-2", now()))
    _send(engine, conversation_id, 3)
    with unit_of_work(engine)() as repos:
        periods = [
            p for p in repos.conversations.list_participations(conversation_id)
            if p.user_id == "user-2"
        ]
    return conversation_id, visible_ranges(periods)


def test_periodos_gravam_os_limites_por_seq(clean_engine: Engine) -> None:
    _, ranges = _two_periods(clean_engine)
    assert ranges == (SeqRange(0, 3), SeqRange(6, None))


@pytest.mark.parametrize(
    ("mode", "point", "limit", "seqs", "more_before", "more_after"),
    [
        (WindowMode.LATEST, None, 4, [3, 7, 8, 9], True, False),
        (WindowMode.LATEST, None, 50, [1, 2, 3, 7, 8, 9], False, False),
        (WindowMode.AFTER, 2, 2, [3, 7], True, True),
        (WindowMode.AFTER, 4, 50, [7, 8, 9], True, False),
        (WindowMode.BEFORE, 7, 10, [1, 2, 3], False, True),
        (WindowMode.BEFORE, 9, 2, [7, 8], True, True),
        (WindowMode.AROUND, 5, 4, [2, 3, 7, 8], True, True),
        (WindowMode.AROUND, 8, 3, [7, 8, 9], True, False),
        (WindowMode.AROUND, 500, 4, [8, 9], True, False),
    ],
)
def test_quatro_modos_so_com_mensagens_dos_periodos(
    clean_engine: Engine,
    mode: WindowMode,
    point: int | None,
    limit: int,
    seqs: list[int],
    more_before: bool,
    more_after: bool,
) -> None:
    conversation_id, ranges = _two_periods(clean_engine)

    with unit_of_work(clean_engine)() as repos:
        window = repos.messages.list_window(conversation_id, ranges, mode, point, limit)

    assert [m.seq for m in window.items] == seqs
    assert (window.has_more_before, window.has_more_after) == (more_before, more_after)


def test_sem_faixa_nao_devolve_nada(clean_engine: Engine) -> None:
    conversation_id, _ = _two_periods(clean_engine)

    with unit_of_work(clean_engine)() as repos:
        window = repos.messages.list_window(conversation_id, (), WindowMode.LATEST, None, 50)

    assert window.items == () and not window.has_more_before and not window.has_more_after


def test_ultima_mensagem_e_nao_lida_seguem_as_faixas(clean_engine: Engine) -> None:
    conversation_id, ranges = _two_periods(clean_engine)

    with unit_of_work(clean_engine)() as repos:
        so_o_primeiro = repos.messages.facts_for(
            "user-2", [(conversation_id, ranges[:1], 0)]
        )
        os_dois = repos.messages.facts_for("user-2", [(conversation_id, ranges, 6)])

    primeiro = so_o_primeiro[conversation_id]
    assert primeiro.last_message is not None and primeiro.last_message.seq == 3
    # Periodo encerrado nao tem nao lida.
    assert not primeiro.has_unread
    ultimo = os_dois[conversation_id]
    assert ultimo.last_message is not None and ultimo.last_message.seq == 9
    assert ultimo.has_unread
