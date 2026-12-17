"""Limites do periodo gravados sob a trava da conversa (SPEC-026, T010; pesquisa R1).

A mensagem enviada ao mesmo tempo que a remocao ou a entrada de um participante fica
dentro ou fora do periodo pelo `seq`, nunca nos dois: quem pega a trava primeiro decide.
Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable

from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from sqlalchemy import Engine

from chat_api.application.ports.repositories import Repositories
from chat_api.domain.message import Message
from chat_api.domain.message_window import WindowMode
from chat_api.domain.participation import (
    LeftReason,
    Participation,
    open_period,
    visible_ranges,
)

pytestmark = requires_postgres

WAIT_SECONDS = 10.0
BLOCKED_SECONDS = 0.3


def _remove(repos: Repositories, conversation_id: str) -> None:
    repos.conversations.close_participation(
        conversation_id, "user-2", now(), LeftReason.REMOVED, removed_by="user-1"
    )


def _join(repos: Repositories, conversation_id: str) -> None:
    repos.conversations.open_participation(conversation_id, open_period("user-3", now()))


def _send_in_thread(engine: Engine, conversation_id: str, sent: list[Message]) -> threading.Thread:
    def send() -> None:
        with unit_of_work(engine)() as repos:
            repos.conversations.lock_conversation(conversation_id)
            message, _ = repos.messages.append(
                conversation_id, "user-1", str(uuid.uuid4()), "ao mesmo tempo"
            )
            sent.append(message)

    return threading.Thread(target=send)


def _change_holding_lock(
    engine: Engine,
    conversation_id: str,
    change: Callable[[Repositories, str], None],
    locked: threading.Event,
    release: threading.Event,
) -> threading.Thread:
    def run() -> None:
        with unit_of_work(engine)() as repos:
            repos.conversations.lock_conversation(conversation_id)
            change(repos, conversation_id)
            locked.set()
            release.wait(WAIT_SECONDS)

    return threading.Thread(target=run)


def _period(engine: Engine, conversation_id: str, user_id: str) -> Participation:
    with unit_of_work(engine)() as repos:
        periods = [
            p for p in repos.conversations.list_participations(conversation_id)
            if p.user_id == user_id
        ]
    assert len(periods) == 1
    return periods[0]


def _visible_seqs(engine: Engine, conversation_id: str, period: Participation) -> list[int]:
    with unit_of_work(engine)() as repos:
        window = repos.messages.list_window(
            conversation_id, visible_ranges([period]), WindowMode.LATEST, None, 100
        )
    return [m.seq for m in window.items]


def _send_one(engine: Engine, conversation_id: str) -> None:
    with unit_of_work(engine)() as repos:
        repos.conversations.lock_conversation(conversation_id)
        repos.messages.append(conversation_id, "user-1", str(uuid.uuid4()), "antes")


def _race_change_first(
    engine: Engine, conversation_id: str, change: Callable[[Repositories, str], None]
) -> Message:
    """A mudanca pega a trava; o envio espera e grava depois do commit dela."""

    locked, release, sent = threading.Event(), threading.Event(), []
    changer = _change_holding_lock(engine, conversation_id, change, locked, release)
    changer.start()
    assert locked.wait(WAIT_SECONDS)
    sender = _send_in_thread(engine, conversation_id, sent)
    sender.start()
    sender.join(BLOCKED_SECONDS)
    # O envio esta parado na trava enquanto a mudanca nao termina.
    assert sender.is_alive() and not sent
    release.set()
    changer.join(WAIT_SECONDS)
    sender.join(WAIT_SECONDS)
    assert len(sent) == 1
    return sent[0]


def _race_send_first(
    engine: Engine, conversation_id: str, change: Callable[[Repositories, str], None]
) -> Message:
    """O envio pega a trava; a mudanca espera e le o `last_seq` ja com a mensagem."""

    locked, release, sent = threading.Event(), threading.Event(), []

    def send_holding_lock() -> None:
        with unit_of_work(engine)() as repos:
            repos.conversations.lock_conversation(conversation_id)
            message, _ = repos.messages.append(
                conversation_id, "user-1", str(uuid.uuid4()), "ao mesmo tempo"
            )
            sent.append(message)
            locked.set()
            release.wait(WAIT_SECONDS)

    done = threading.Event()

    def change_after() -> None:
        with unit_of_work(engine)() as repos:
            repos.conversations.lock_conversation(conversation_id)
            change(repos, conversation_id)
        done.set()

    sender = threading.Thread(target=send_holding_lock)
    sender.start()
    assert locked.wait(WAIT_SECONDS)
    changer = threading.Thread(target=change_after)
    changer.start()
    changer.join(BLOCKED_SECONDS)
    assert changer.is_alive() and not done.is_set()
    release.set()
    sender.join(WAIT_SECONDS)
    changer.join(WAIT_SECONDS)
    assert done.is_set()
    return sent[0]


def test_mensagem_depois_da_remocao_fica_fora_do_periodo(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    _send_one(clean_engine, conversation_id)

    message = _race_change_first(clean_engine, conversation_id, _remove)

    period = _period(clean_engine, conversation_id, "user-2")
    assert period.left_seq == 1 and message.seq == 2
    assert _visible_seqs(clean_engine, conversation_id, period) == [1]


def test_mensagem_antes_da_remocao_fica_dentro_do_periodo(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    _send_one(clean_engine, conversation_id)

    message = _race_send_first(clean_engine, conversation_id, _remove)

    period = _period(clean_engine, conversation_id, "user-2")
    assert message.seq == 2 and period.left_seq == 2
    assert _visible_seqs(clean_engine, conversation_id, period) == [1, 2]


def test_mensagem_depois_da_entrada_fica_dentro_do_periodo(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    _send_one(clean_engine, conversation_id)

    message = _race_change_first(clean_engine, conversation_id, _join)

    period = _period(clean_engine, conversation_id, "user-3")
    assert period.joined_seq == 1 and message.seq == 2
    assert _visible_seqs(clean_engine, conversation_id, period) == [2]


def test_mensagem_antes_da_entrada_fica_fora_do_periodo(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    _send_one(clean_engine, conversation_id)

    message = _race_send_first(clean_engine, conversation_id, _join)

    period = _period(clean_engine, conversation_id, "user-3")
    assert message.seq == 2 and period.joined_seq == 2
    assert _visible_seqs(clean_engine, conversation_id, period) == []


def test_varios_envios_com_a_remocao_dividem_as_mensagens_pelo_seq(
    clean_engine: Engine,
) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    sent: list[Message] = []
    senders = [_send_in_thread(clean_engine, conversation_id, sent) for _ in range(10)]

    def remove() -> None:
        with unit_of_work(clean_engine)() as repos:
            repos.conversations.lock_conversation(conversation_id)
            _remove(repos, conversation_id)

    remover = threading.Thread(target=remove)
    for thread in [*senders[:5], remover, *senders[5:]]:
        thread.start()
    for thread in [*senders, remover]:
        thread.join(WAIT_SECONDS)

    period = _period(clean_engine, conversation_id, "user-2")
    assert period.left_seq is not None
    assert sorted(m.seq for m in sent) == list(range(1, 11))
    # Cada mensagem fica de um lado so: dentro ate o `left_seq`, fora depois dele.
    inside = [m.seq for m in sent if m.seq <= period.left_seq]
    assert _visible_seqs(clean_engine, conversation_id, period) == sorted(inside)
